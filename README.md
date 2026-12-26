# capa-web

Landing, privacy policy, terms and support pages for **Capa: AI Photo Studio**, served at https://www.heycapa.com via GitHub Pages.

- `site/` is the published folder (static HTML/CSS, no build step at deploy). Pages: `/`, `/support/`, `/privacy/`, `/terms/`, `404.html`. The app links `/privacy`, `/terms`, `/support` (capa-ios `AppBrand.swift`).
- 9 languages, same set as the app: English at `/`, then `/ko/`, `/ja/`, `/zh-hans/`, `/zh-hant/`, `/es/`, `/fr/`, `/de/`, `/pt-br/`. Every page has hreflang alternates, the sitemap lists them, and a globe menu switches language. On a first visit to an English page the browser language picks the page once; a choice made in the menu is remembered (localStorage `capa-lang`).
- Copy lives in `tools/i18n/<lang>.py` (same keys as `en.py`; the build fails if a language misses one). Edit, run `python3 tools/build.py`, commit `site/`. Write each language natively, not as a translation; legal sections may differ per country (Korea PIPA, GDPR, LGPD, APPI, Taiwan PDPA).
- Voice per language follows the app: ko 해요체, ja です・ます, zh 你, es tú, fr vous, de du, pt-BR você. Product name: 카파 / カパ / 卡帕 in CJK, Capa elsewhere.
- Account deletion link: `/privacy/#deleting-your-account` (same id in every language, set in the `sections` entry) is the account deletion URL for Google Play. Keep the id when editing that section.
- Code links: `/code/?code=SPRING-50` (all languages, noindex) shows the code and opens `capa://redeem?code=…`, which lands on Profile › Enter code in the app with the code filled in. Promo and invite codes both work there. The app's share button on that screen sends this link.
- App links: `/.well-known/apple-app-site-association` (built by `tools/build.py`, `APPLE_APP_ID` = `4H4Z446LHS.com.sablers.capa`) sends `/invite/`, `/code/` and `/app/` (every language folder too) straight to the app when it's installed (capa-ios `applinks:www.heycapa.com`). Only `www` works: the apex 301s to www and Apple doesn't follow redirects for this file, so shared links always start with `https://www.heycapa.com/`. The Pages workflow uploads hidden files (`include-hidden-files: true`), which `.well-known` needs. Android `/.well-known/assetlinks.json` (`ANDROID_CERT_SHA256`) lists the Play app signing key fingerprints and the upload key, for package `com.sablers.capa`.
- `/app/` is the one "get the app" link: installed → the app opens; otherwise iPhone → App Store, Android → Google Play (with `?link=` passed on as the install referrer), desktop → buttons. `APP_STORE_LIVE` / `PLAY_LIVE` switch the stores on; until then it points to the beta page. Invite and code pages send "Get Capa" there and copy their own link first, so the app picks it up on first launch (a Paste button on Home).
- Smart app banner: `apple-itunes-app` with `app-argument` = the page's address (query included) on every page; Safari shows it once the app is on the store.
- `site/CNAME` = `www.heycapa.com`. Apex `heycapa.com` redirects to www (GitHub Pages).
- Deploy: push to `main` → `.github/workflows/pages.yml` publishes `site/`.
- DNS: heycapa.com is delegated to our Technitium (ns1/ns2.whitekiwi.link), not Porkbun. Records live in infra `services/technitium/terraform/public-zones.json`: apex A/AAAA → GitHub Pages IPs, `www` CNAME → `sablers.github.io`, `api` → edge.whitekiwi.link (capa-server).
- Colours follow [sablers/capa-design](https://github.com/sablers/capa-design) tokens. Screens and icon come from its `specimens/` and `brand/`.
- Link previews: every page has Open Graph and Twitter tags with a preview image in its own language, `site/assets/og/<lang>.png` (invites: `invite-<lang>.png`). Redraw them after a copy change with `python3 tools/og.py` (needs Chrome and the fonts listed in its docstring).
- Search: JSON-LD (Organization, WebSite, MobileApplication on home; FAQPage on support), sitemap with hreflang and lastmod, `robots.txt` that names AI search crawlers (OAI-SearchBot, ChatGPT-User, PerplexityBot, Claude-SearchBot, …) as welcome, and `/llms.txt` built from the English copy.
- Search engine ownership: Google Search Console uses a DNS TXT record on heycapa.com (Technitium). Naver and Bing tags go in `VERIFY` in `tools/build.py`. The Naver tag is written into every page; Bing stays on the English home page.
- IndexNow: after each deploy the workflow sends every sitemap URL to api.indexnow.org (Bing, Naver, Yandex, Seznam). The key file is `site/<INDEXNOW_KEY>.txt`.
- Local preview: `cd site && python3 -m http.server 8000`.
- Contact: support@sablers.com (support), dev@sablers.com (development).
