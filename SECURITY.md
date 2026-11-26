# Security policy

ForgeAI is a research and recruitment-assignment prototype. Do not use it with sensitive production data or expose the dashboard publicly with a personal provider key.

## Reporting a vulnerability

Do not include API keys, private documents, or exploitable details in a public issue. Contact the repository owner privately using the contact method listed on their GitHub profile. Revoke any credential that may have been exposed and replace it through the provider's official console.

## Credential handling

Keep provider credentials in a local `.env` file or environment variable. `.env` is ignored by Git; `.env.example` is safe to commit and must remain empty of real credentials. Treat credentials pasted into chat, issue trackers, screenshots, or logs as exposed.
