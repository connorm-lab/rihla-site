# Site Name

A static website hosted on [Cloudflare Workers](https://developers.cloudflare.com/workers/) using static assets, with automatic deployment from GitHub.

**Live site:** https://your-site.workers.dev <!-- replace with your URL or custom domain -->

## Project structure

```
.
├── public/            # Site files served by Cloudflare (HTML, CSS, JS, images)
│   └── index.html
├── wrangler.jsonc     # Cloudflare Worker configuration
├── .gitignore
└── README.md
```

Everything inside `public/` is deployed as-is. Anything outside it (including this README) is not served.

## Configuration

`wrangler.jsonc` points Cloudflare at the static assets directory:

```jsonc
{
  "name": "my-site",
  "compatibility_date": "2026-11-25",
  "assets": { "directory": "./public" }
}
```

The `name` must match the Worker name in the Cloudflare dashboard.

## Local development

Clone the repo:

```bash
git clone https://github.com/<your-username>/<repo-name>.git
cd <repo-name>
```

Preview locally with any of these:

```bash
# Option 1: Wrangler (matches production behaviour)
npx wrangler dev

# Option 2: simple static server
npx serve public
```

Or use the **Live Server** extension in VS Code and open `public/index.html`.

## Deployment

Deployment is automatic via Cloudflare Workers Builds, connected to this GitHub repo.

| Action | Result |
| --- | --- |
| Push to `main` | Builds and deploys to production |
| Push to another branch | Preview build only (if enabled in Cloudflare settings) |

Typical workflow:

```bash
git add .
git commit -m "Describe your change"
git push
```

Build settings in Cloudflare (**Workers & Pages → your Worker → Settings → Builds**):

- **Build command:** *(none)*
- **Deploy command:** `npx wrangler deploy`
- **Production branch:** `main`

Build status and logs are available in the Cloudflare dashboard under the Worker's **Deployments** and **Builds** tabs.

## Custom domain

Domains are managed under **Settings → Domains & Routes** on the Worker in the Cloudflare dashboard.

## Troubleshooting

- **Build fails:** check the build log in the Cloudflare dashboard. Confirm `wrangler.jsonc` exists in the repo root and `assets.directory` matches your folder name.
- **Changes don't appear:** confirm the push went to the production branch, the build succeeded, and then hard refresh (`Ctrl+Shift+R`).
- **Deployed to the wrong Worker:** the `name` in `wrangler.jsonc` must exactly match the existing Worker.

## License

Add your license here (e.g. MIT), or remove this section.