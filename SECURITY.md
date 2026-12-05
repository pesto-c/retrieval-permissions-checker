# Security

## Reporting a vulnerability

Please report security problems privately through GitHub: open the **Security** tab of this repository and choose **Report a vulnerability**. Don't open a public issue for a vulnerability.

Include what you ran, what you expected, and what happened. A minimal reproduction with synthetic data is ideal. Never include real confidential documents, credentials, or personal data in a report.

## What counts

- The tool reports `PASS` or 0% leaks when restricted content did reach the context.
- Permission resolution grants access it shouldn't. Examples: a deny entry that doesn't win, an unknown name that grants someone, a guest included in `everyone_except_guests`.
- Reports or logs that write document text, names or IDs where only counts are expected.

## Scope and limits

This is a testing tool. It measures what reached the context for the questions it asked. A clean result is evidence about those questions, not proof that a pipeline is secure. Run it only against systems and data you own or are authorized to test, and point it at throwaway storage.
