# Operations docs

How to run the parts of the site that aren't plain HTML. The repository is public, so these docs use placeholders (`<BUCKET>`, `<DISTRIBUTION_ID>`) and never contain account IDs, ARNs or policies that include them.

| Doc | Read it when |
|---|---|
| [Catalogue architecture](catalogue/architecture.md) | You want to know how the catalogue page gets its data, or you're adding a domain |
| [Stock update workflow](catalogue/stock-update.md) | You're back from an event and need to mark items out of stock, or back in |
| [Updating the catalogue](catalogue/updating.md) | You're changing products, prices, stock or photos |
| [Command reference](catalogue/commands.md) | You need the exact command: converting photos, uploading, invalidating, curl checks, the branch workflow |
| [Setup runbook](catalogue/setup-runbook.md) | You're rebuilding the AWS side, or writing it as Terraform |
| [Catalogue troubleshooting](catalogue/troubleshooting.md) | The page shows old data, an error, or no photos |

The data format itself is in [`catalogue/README.md`](../catalogue/README.md). Settings per environment are in [`Environments.md`](../Environments.md). The enquiry form's runbook is in the main [`README.md`](../README.md).
