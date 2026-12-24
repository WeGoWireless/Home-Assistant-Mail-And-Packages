![GitHub License](https://img.shields.io/github/license/moralmunky/Home-Assistant-Mail-And-Packages)
[![hacs_badge](https://img.shields.io/badge/HACS-Default-orange.svg)](https://github.com/hacs/integration)
![GitHub release (latest by date)](https://img.shields.io/github/v/release/moralmunky/Home-Assistant-Mail-And-Packages)
![CI](https://github.com/moralmunky/Home-Assistant-Mail-And-Packages/workflows/CI/badge.svg?branch=dev)
![CodeQL](https://github.com/moralmunky/Home-Assistant-Mail-And-Packages/workflows/CodeQL/badge.svg?branch=dev)
![Codecov branch](https://img.shields.io/codecov/c/github/moralmunky/Home-Assistant-Mail-And-Packages/dev)

![GitHub contributors](https://img.shields.io/github/contributors/moralmunky/Home-Assistant-Mail-And-Packages)
![GitHub commit activity](https://img.shields.io/github/commit-activity/y/moralmunky/Home-Assistant-Mail-And-Packages)
![GitHub last commit](https://img.shields.io/github/last-commit/moralmunky/Home-Assistant-Mail-And-Packages/dev)

## About Mail and Packages

The [Mail and Packages integration](https://github.com/moralmunky/Home-Assistant-Mail-And-Packages) connects to your email account and creates sensors tracking mail and packages scheduled for delivery **today**. It counts in-transit and delivered packages per shipper, generates a rotating GIF of USPS Informed Delivery mail images, and keeps everything completely local — no external services involved.

## Credits

Huge contributions from [@firstof9](https://github.com/firstof9) moving the project forward and keeping it active!

<a href="https://www.buymeacoffee.com/Moralmunky" target="_blank"><img src="/docs/coffee.png" alt="Buy Us A Coffee" height="51px" width="217px" /></a>

## Features

- Per-shipper sensors for packages in transit, delivered, and exceptions
- USPS Informed Delivery — mail piece count and rotating GIF of today's mail images
- Camera entities per shipper with delivery images pulled directly from emails
- OAuth2 authentication support for Microsoft (Outlook/Exchange) and Google (Gmail)
- Email forwarding service support — match carrier emails via a forwarding header (e.g. SimpleLogin) or a per-carrier address list
- LLM vision grid image generation for use with AI-based automations
- All processing done locally on your Home Assistant instance — no data leaves your network

## How it works

From your Home Assistant instance, the integration connects via IMAP to the email account where your shipment notifications are sent. It checks the subject lines of today's emails from [supported shippers](https://github.com/moralmunky/Home-Assistant-Mail-And-Packages/wiki/Supported-Shipper-Requirements) against known delivery status language and counts matches. For USPS Informed Delivery emails it also downloads the mail piece images and combines them into a rotating GIF.

See the [wiki](https://github.com/moralmunky/Home-Assistant-Mail-And-Packages/wiki) for full details.

> **Note:** The integration does not delete or modify your emails. Do not delete delivery emails on the day they arrive, as the integration needs to find them during its scans. You can filter shipping notifications into a dedicated folder and point the integration at that folder. Delivery images revert to the no-mail placeholder after the first scan past midnight, local time.

> **Privacy / Security:** All processing is done locally. No data is sent outside your Home Assistant instance. Files stored in the `www` folder are [publicly accessible](https://www.home-assistant.io/integrations/http/#hosting-files) by default — image filenames are randomised to reduce exposure. Two sensors are available for use in notifications:
> - `sensor.mail_image_system_path`
> - `sensor.mail_image_url` *(requires `External_URL` or `Internal_URL` to be set in HA general settings)*

## Installation

### HACS (recommended)

Mail and Packages is available in the [HACS](https://hacs.xyz) default store. Search for **Mail and Packages** and install from there.

### Manual

Copy the `custom_components/mail_and_packages` folder into your Home Assistant `custom_components` directory and restart.

## Microsoft OAuth — optional tenant ID

For a single-tenant Microsoft Entra application, select **OAuth2 - Microsoft (Outlook/Exchange)** in the Mail and Packages setup or reconfiguration flow, then enter the application's **Directory (tenant) ID** in the optional **Microsoft Tenant ID** field. Use the GUID from the app registration overview, not the Application (client) ID.

- Leave the field empty for the existing Microsoft `common` endpoints.
- The tenant is stored with the local integration entry and is used for authorization, code exchange and token refresh.
- To update an existing account, use **Settings → Devices & services → Mail and Packages → Reconfigure** (or enter the tenant when prompted during reauthentication). Complete Microsoft authorization if requested. Keep the same mail host, username and application credentials; do not delete or add a new integration entry.
- The existing Home Assistant Application Credentials client ID and secret remain separate. Do not hardcode tenant IDs or credentials into the source.
- If you previously edited `application_credentials.py` manually, set the same tenant ID in the new field after installing the updated integration. Back up Home Assistant first.

Google OAuth and password-based IMAP do not use this field.

## Support & Documentation

| Resource | Link |
|---|---|
| Configuration & email settings | [Wiki](https://github.com/moralmunky/Home-Assistant-Mail-And-Packages/wiki/Configuration-and-Email-Settings) |
| Supported shippers & requirements | [Wiki](https://github.com/moralmunky/Home-Assistant-Mail-And-Packages/wiki/Supported-Shipper-Requirements) |
| Troubleshooting | [Wiki](https://github.com/moralmunky/Home-Assistant-Mail-And-Packages/wiki/Troubleshooting) |
| USPS Informed Delivery image | [Wiki](https://github.com/moralmunky/Home-Assistant-Mail-And-Packages/wiki/USPS-Informed-Delivery-Image) |
| Text summary templates | [Wiki](https://github.com/moralmunky/Home-Assistant-Mail-And-Packages/wiki/Mail-Summary-Message) |
| Notification examples | [Wiki](https://github.com/moralmunky/Home-Assistant-Mail-And-Packages/wiki/Notifications) |

## Contributing

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines and [DEVCONTAINER.md](DEVCONTAINER.md) for setting up a local development environment. All PRs and releases are based on the `dev` branch.
