# GitHub Pages deployment

The five-game Russian Campaign is a browser-only static site, published at
https://robert-kurcina.github.io/vpg-rc/ when Pages has been enabled and a deployment succeeds.

## Publication prerequisite

**Do not publish until redistribution rights for all included supplied artwork,
maps, reference rulebooks and other third-party assets are confirmed.** The
existing static release builder intentionally labels its output a *private
candidate*. This setup adds an opt-in deployment mechanism, not a license
assessment or automatic public-release authorization.

## One-time repository setup

1. Merge the GitHub Pages deployment PR.
2. Open **Settings → Pages → Build and deployment → Source** and choose
   **GitHub Actions** (not "Deploy from a branch"). GitHub App connections
   without repository administration API access cannot apply this setting.
3. After source rights are confirmed, open **Actions → Publish Russian Campaign
   to GitHub Pages → Run workflow**, select `main`, and start the workflow.
4. Wait until the `deploy` job succeeds, then open
   https://robert-kurcina.github.io/vpg-rc/.
5. Verify all five game links and a fresh save/resume round trip on the hosted
   origin. Saved missions remain browser-local; `localhost` saves do **not**
   automatically transfer to the `github.io` origin. Export/import JSON when
   transferring saves.

## Release design

- **No automatic publication:** the workflow is `workflow_dispatch` only.
- **No source-directory publishing:** stage only the files selected by
  `scripts/build-static-release.py`, which excludes tests, audit records,
  source-development directories and lab routes.
- **Validation:** check generated browser bundles, build, verify static
  references and file hashes, and HTTP-check paths beneath a non-root prefix.
- **Artifact:** upload the verified staged website with `.nojekyll`.
- **Permissions:** the build job has read-only repository access; only the
  deployment job obtains `pages: write` and `id-token: write`.
- **Subpath:** the app uses relative asset references, allowing
  `/vpg-rc/` rather than the host root.
- **Versioning:** `STATIC_MANIFEST.json` records the files and package
  version as produced by the existing builder.
- **Rollback:** re-run the workflow on a known-good branch or commit (when
  selectable), or revert the relevant change on `main` and manually deploy.

## Troubleshooting

- If deployment reports Pages is not configured for Actions, confirm
  **Settings → Pages → Source → GitHub Actions**.
- If the `stage` job fails, review its generated-bundle and
  static-reference checks; do not publish a partial output.
- If a game loads but images or engine scripts 404, inspect browser network
  requests and confirm all URLs are under `/vpg-rc/`; do not replace the
  verified release with the full development repository.
- For real-browser smoke tests, run
  `python3 tests/mission-hosted-v693.py --url https://robert-kurcina.github.io/vpg-rc/index.html`
  in an environment with Playwright and Chromium.

The workflow does not claim that redistribution rights are established or
that a successful static build proves every interactive game path.
