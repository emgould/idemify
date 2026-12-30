# idemify.org

Run from the repository root in a Python virtual environment with Node and npm installed.

```sh
python -m pip install -e tools/registry
idemify registry export --output registry.json --vectors-output registry-vectors
npm --prefix sdk/typescript ci --ignore-scripts
npm --prefix sdk/typescript run build
node site/build.mjs
python -m http.server 8000 --directory site/public --bind 127.0.0.1
```

Open http://127.0.0.1:8000 or open the generated index.html directly. Rebuild after changing the registry or TypeScript SDK. The page embeds the exported definitions and the compiled SDK constructor. If that constructor gains dependencies, update the build and rerun the browser tests.

## Add or revise a guide

Edit [routes.mjs](routes.mjs). Use a unique lowercase hyphenated slug, title and description. Supply a question as the H1, a homepage demo ID, related slugs and public repository source paths. Write plain paragraphs and code blocks with synthetic inputs, expected results, limits and a next step. SDK file blocks must be explicitly allowed in the build and exercised by the SDK checks.

Add new slugs to the independent list in [test_discovery.py](test_discovery.py). Update the expected page count and the Pages workflow filters for new inputs. The build replaces site/public on every run. Keep hand-authored files outside it. Review each guide through the HTTP preview, including its demo link. Direct file preview supports the original homepage interactions. Directory links need HTTP.

The sitemap, metadata and experimental discovery files share the route list. Only the three named specifications, the license and approved SDK examples are inlined from outside the site. Review changes to those inputs before publication. The text files make no promises about indexing or AI retrieval. Keep private previews access-controlled. Robots directives are public.

The social image ships as a checked-in PNG. Run `python site/card.py` after installing Playwright and Chromium to regenerate it from the logo and bundled Inter font.

## Opening film

The site and [repository README](../README.md) use [the same MP4](../assets/idemify.mp4). The [film source and render instructions](film/README.md) are maintained here. Only the finished MP4 ships with the website.

## Browser checks

```sh
python -m pip install playwright
python -m playwright install chromium
python -m unittest discover -s examples/governance
python site/test_discovery.py
sh site/test_sdks.sh
python site/test.py
```

The SDK check requires Go and stable Rust alongside Node and Python. The discovery check rebuilds the site and compares every output. Chromium checks the loopback preview with and without JavaScript, then opens the local homepage. The test exercises recipient allowlists across To, Cc and Bcc, approval scope across agents and meetings, denial, reuse, revocation, lock handoff, filtering, invalid inputs, layout and all exported vectors. Set CHROMIUM to use a local Chromium binary.

## Publish on GitHub Pages

The [Idemify Pages workflow](../.github/workflows/pages.yml) builds and tests site changes on pull requests. Merging does not publish. Only `emgould` can publish by manually running the workflow on public `emgould/idemify` from `main` with **Publish** checked. For a rerun to publish, `emgould` must have started both the original run and the rerun. The build has read access and only the deployment job gets Pages deployment permissions. No coordination endpoint, API token or DNS provider credential is needed.

1. In the owner's [GitHub Pages settings](https://github.com/settings/pages), verify `idemify.org` with the TXT record GitHub generates. In [Squarespace Domains](https://account.squarespace.com/domains), choose **idemify.org → DNS → DNS Settings**. Use the host GitHub provides, removing the trailing domain if Squarespace adds it. Keep the TXT record after verification. This can be done before launch.
2. On the final public repository, select **Settings → Pages → Build and deployment → Source → GitHub Actions**. Limit the github-pages deployment environment to main. Do not configure the development archive as the host.
3. Open **Actions → Idemify Pages → Run workflow**, select main and check Publish. A run with Publish unchecked only validates the build. Confirm the deployment URL works and the lock demo and registry load. Relative asset links work at the default project URL and at the custom domain.
4. In repository **Settings → Pages**, add `idemify.org` as the custom domain and save it **before** changing web DNS. GitHub Actions deployments use this setting, so a CNAME file in the artifact is unnecessary.
5. In Squarespace DNS Settings, save a copy of the existing records. Replace only conflicting parking or website records at the root and www. Preserve mail, verification and unrelated records. Use the default TTL. Add each row separately.

| Host | Type | Value |
| --- | --- | --- |
| @ | A | 185.199.108.153 |
| @ | A | 185.199.109.153 |
| @ | A | 185.199.110.153 |
| @ | A | 185.199.111.153 |
| www | CNAME | emgould.github.io |

6. After GitHub's DNS check and certificate issuance, enable **Enforce HTTPS**. Allow up to 24 hours for DNS changes. Confirm both hostnames resolve to the HTTPS apex site. Verify the film, the registry download and the links to GitHub while signed out.

For updates, run the workflow on a reviewed main commit. To roll back, revert the change through a PR and publish main again. If retiring Pages, remove its web DNS records before detaching the domain.

See GitHub's [domain verification](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/verifying-your-custom-domain-for-github-pages) and [custom domain instructions](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site).

The build runs `python examples/governance/run.py --json` with the registry tooling dependencies. It embeds only the synthetic policy matrix for the governance demo. Keep real company data outside the site build.
