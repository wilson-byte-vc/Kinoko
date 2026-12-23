<!-- SECURITY.md: GitHub shows this file on the repo's "Security" tab. -->
# Security policy

Kinoko きのこ is a student project (team G09) for Multimedia University students.
It is course work, not a commercial service, so there is no bug bounty and replies are best effort.

## Supported version

<!-- We have no numbered releases, only the main branch, so there is only one thing to support. -->
Only the latest code on the `main` branch is supported. Older branches and commits are not fixed.

## Reporting a vulnerability

Please do not open a public issue or pull request for a security problem,
because anyone could read it before it is fixed.

Use GitHub's private report instead:

1. Open the **Security** tab of this repository.
2. Click **Report a vulnerability**.
3. Describe the problem.

<!-- This works because "Private vulnerability reporting" is switched on for this repo. -->

Please include:

- what you found, and the page or URL it is on
- the steps to repeat it
- what someone could see or do because of it

Please use test accounts. Do not include real student IDs, ID card photos or other
people's personal data in a report.

## What counts as a security problem

- Logging in as another student, or reaching `/admin/` without a staff account
- Seeing another student's private information (email, student ID, ID card photo)
- Uploading something harmful through the ID photo upload

Ordinary bugs (a button that does nothing, wrong text) are not security problems.
Use **More, then Report a problem** inside the app for those.

## What to expect

<!-- These are promises the team makes. Change them to what you can really keep. -->
- We aim to reply within 7 days.
- We will tell you when it is fixed.
