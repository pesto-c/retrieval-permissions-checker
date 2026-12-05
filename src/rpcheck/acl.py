"""Resolve messy, real-world permissions to the set of people who may read each row.

A row grants `readers` and may `deny` names; deny wins, as in Microsoft Graph connector ACLs. A name is a person,
a group (members may be groups, to any depth), `everyone`, or `everyone_except_guests`.

The groups file maps group names to members and may carry two reserved keys:
  "$people": every person in the directory. With it, a name that is neither a person nor a group is unknown and
             grants nobody (fail closed); the report counts these. Without it, unknown names are taken as people.
  "$guests": people or groups that `everyone_except_guests` leaves out.
"""

from __future__ import annotations

from collections import Counter

EVERYONE = "everyone"
EVERYONE_EXCEPT_GUESTS = "everyone_except_guests"
_SPECIAL = (EVERYONE, EVERYONE_EXCEPT_GUESTS)


def names(value) -> list[str]:
    """A list, or a `;`-separated string, of names."""
    items = value.split(";") if isinstance(value, str) else list(value or [])
    return [n.strip() for n in map(str, items) if n.strip()]


class Directory:
    def __init__(self, groups: dict | None = None, named: set[str] | None = None) -> None:
        groups = dict(groups or {})
        people = groups.pop("$people", None)
        guests = groups.pop("$guests", [])
        self.groups = {str(k): names(v) for k, v in groups.items()}
        self.unknown: Counter = Counter()
        self.closed = people is not None
        if self.closed:
            self.people = frozenset(names(people))
        else:
            leaves = {m for members in self.groups.values() for m in members if m not in self.groups}
            self.people = frozenset((leaves | set(named or ())) - set(self.groups) - set(_SPECIAL))
        self.guests = self._expand(names(guests), nested=True, count=False)

    @property
    def nested(self) -> bool:
        """True if any group has another group as a member."""
        return any(m in self.groups for members in self.groups.values() for m in members)

    def _members(self, group: str, seen: set[str]) -> set[str]:
        out = set()
        for m in self.groups[group]:
            if m in self.groups:
                if m not in seen:
                    seen.add(m)
                    out |= self._members(m, seen)
            else:
                out.add(m)
        return out

    def _expand(self, items: list[str], nested: bool, count: bool = True) -> frozenset[str]:
        out = set()
        for name in items:
            if name == EVERYONE:
                out |= self.people
            elif name == EVERYONE_EXCEPT_GUESTS:
                out |= self.people - self.guests
            elif name in self.groups:
                # without nesting, a pipeline that expands only one level sees subgroup names, which match no one
                out |= self._members(name, {name}) if nested else set(self.groups[name])
            elif not self.closed or name in self.people:
                out.add(name)
            elif count:
                self.unknown[name] += 1
        return frozenset(out)

    def resolve(self, grant, deny=None, nested: bool = True, count: bool = True) -> frozenset[str]:
        return self._expand(names(grant), nested, count) - self._expand(names(deny), nested, count)

    def grants(self, grant, count: bool = False) -> frozenset[str]:
        return self._expand(names(grant), True, count)
