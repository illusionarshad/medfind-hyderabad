# MedFind Hyderabad — actions requiring repository owner

No action is needed from the owner at this moment. These are the only known external gates; we will request them when the project is ready for each step.

## 1. Enable GitHub Pages (one-time hosting setup)
Why: The connected GitHub integration can manage repository files but does not expose the Pages site creation/settings endpoint. GitHub's REST API requires Pages write plus Administration write permission to create/configure a Pages site.

When requested:
1. Open https://github.com/illusionarshad/medfind-hyderabad/settings/pages
2. Under **Build and deployment**, choose **Source: GitHub Actions**.
3. Save if GitHub presents a save action.
4. Tell the project assistant that Pages is enabled so the deployment workflow can be rechecked.

Do not share any password, personal access token, or secret in chat.

## 2. ABDM Drug Registry sandbox access (only if API access is required)
Why: Government guidance says developers apply through the ABDM sandbox for API access and documentation. The exact Drug Registry API contract and access requirements must be confirmed; generic ABDM health-record APIs are not a substitute.

When requested, the owner may need to create or approve a sandbox integrator account and provide the non-secret application/project details required by the official portal. Never paste API keys, client secrets, OTPs, or passwords into chat or commit them to this public repository. Secrets must be stored in a server-side secret manager after a backend is selected.

## Safety
The owner should not upload patient information or prescription images to this project during the MVP. The app is intended for medicine product research, not patient record handling or prescribing.
