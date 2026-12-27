#!/usr/bin/env python3
"""Generates site/**/index.html for every language. Run: python3 tools/build.py

Copy lives in tools/i18n/<lang>.py (one dict per language, same shape as en.py).
English is served at /, every other language under its own prefix (/ko/, /ja/, ...).
"""
import html
import re
import importlib.util
import json
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / "site"
DOMAIN = "https://www.heycapa.com"
EMAIL = "support@sablers.com"
# Search engine ownership tags (Google Search Console, Naver Search Advisor, Bing Webmaster).
# Paste the content="" value each one gives you; empty ones are left out.
# Naver is written on every page (a first visit to the English home redirects by browser
# language). Google and Bing stay on the English home page.
VERIFY = {
    "google-site-verification": "",
    "naver-site-verification": "40f5e296affc9a323f057fae66df6ae0fca18fd0",
    "msvalidate.01": "",
}
# PostHog error tracking (project Capa 824231, US). A public client key; empty = no script.
# Only JavaScript errors are sent: no page views, clicks, replay, cookies or storage. URLs lose their
# query (invite and code links carry codes) and messages are scrubbed in before_send.
POSTHOG_KEY = "phc_xdqSvg2CKyUZJjow2s7m7vn2v2Wj9Mn8oPxnqymzcPzL"
POSTHOG_HOST = "https://us.i.posthog.com"
# App Store app "Capa: AI Photo Studio" (Apple ID 6847254800). The Safari smart app banner is on every page:
# it shows nothing until the app is on the store, then "Get" (not installed) or "Open" (installed, with the
# page's own address passed to the app as app-argument).
APP_STORE_ID = "6847254800"
# True once Capa is public on the App Store: "Get Capa" buttons and /app/ go to the store. Until then they
# open the support page (beta), since the store page would say the app isn't available.
APP_STORE_LIVE = False
APP_STORE_URL = f"https://apps.apple.com/app/id{APP_STORE_ID}"
# Google Play, once the Android app is public there. The link carries the invite/code link as the install
# referrer, so the app reads it on first launch (Play Install Referrer API).
PLAY_PACKAGE = "com.sablers.capa"
PLAY_LIVE = True
# Universal links / App Links: these paths open the app when it is installed (every language folder too).
# The app handles /invite/ and /code/; /app/ just opens it (and sends everyone else to their store).
APP_LINK_PATHS = ["invite", "code", "app"]
APPLE_APP_ID = "4H4Z446LHS.com.sablers.capa"  # <Team ID>.<bundle id>
# Android App Links: SHA-256 fingerprints of the signing certificates (Play Console › App integrity › App
# signing key, plus the upload key for sideloaded and Firebase App Distribution builds).
ANDROID_CERT_SHA256 = [
    # Play app signing key, as Play Console's own Digital Asset Links JSON lists it
    "DF:98:07:DA:B5:14:DD:B4:64:E4:66:2F:15:1B:89:4B:BA:44:69:34:E8:20:18:29:92:4F:30:72:13:E3:9C:C4",
    # Play app signing key shown as "in use" on the same screen
    "80:13:16:8A:B0:4C:41:5C:38:92:A7:3B:3D:99:12:9D:8B:FA:3D:0B:11:85:36:C5:6E:2E:8D:A1:A1:96:2F:0C",
    # Upload key capa-upload
    "D9:A4:8E:50:1E:69:58:0D:46:C9:98:94:BA:5E:5E:2A:71:83:FF:1B:C4:73:47:B1:41:38:EB:78:C6:46:87:6F",
]
# IndexNow key (Bing, Naver, Yandex, Seznam). The key file is served at /<key>.txt and the
# Pages workflow pings api.indexnow.org with the sitemap after each deploy.
INDEXNOW_KEY = "46b5cd85451d3d20d99884517b163c5a"

# (module file, BCP 47 tag for hreflang/lang, URL prefix, og:locale)
LANGS = [
    ("en", "en", "", "en_US"),
    ("ko", "ko", "ko", "ko_KR"),
    ("ja", "ja", "ja", "ja_JP"),
    ("zh_hans", "zh-Hans", "zh-hans", "zh_CN"),
    ("zh_hant", "zh-Hant", "zh-hant", "zh_TW"),
    ("es", "es", "es", "es_ES"),
    ("fr", "fr", "fr", "fr_FR"),
    ("de", "de", "de", "de_DE"),
    ("pt_br", "pt-BR", "pt-br", "pt_BR"),
]
PAGES = ["", "support/", "privacy/", "terms/"]
SEP = {"ja": "：", "zh_hans": "：", "zh_hant": "：", "fr": "\u202f: "}


def load(mod):
    spec = importlib.util.spec_from_file_location(mod, HERE / "i18n" / f"{mod}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.C


C = {mod: load(mod) for mod, *_ in LANGS}


def check_shape(ref, other, path=""):
    """Every language must have the same keys and list lengths as English."""
    if isinstance(ref, dict):
        assert isinstance(other, dict) and set(ref) == set(other), f"keys differ at {path}: {set(ref) ^ set(other)}"
        for k in ref:
            check_shape(ref[k], other[k], f"{path}.{k}")
    elif isinstance(ref, list) and path.endswith(".sections"):
        return  # legal sections follow each country's law and may differ in number
    elif isinstance(ref, list):
        assert isinstance(other, list) and len(ref) == len(other), f"length differs at {path}"
        for i, (a, b) in enumerate(zip(ref, other)):
            check_shape(a, b, f"{path}[{i}]")


for mod, *_ in LANGS[1:]:
    check_shape(C["en"], C[mod], mod)


def base(prefix):
    return f"/{prefix}/" if prefix else "/"


TODAY = date.today().isoformat()
LANG_TAG = {m: t for m, t, _, _ in LANGS}


def plain(s):
    """HTML fragment to plain text (for JSON-LD and llms.txt)."""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def esc(s):
    return html.escape(s, quote=True)


def fill(s, c, prefix, link_text):
    link = f'<a href="{base(prefix)}privacy/">{link_text}</a>'
    return s.replace("{privacy}", link).replace("{email}", EMAIL)


# First visit to an English page: send the visitor to their browser language once.
# A language picked in the menu is remembered and always wins.
DETECT = """<script>
(function(){try{
if(localStorage.getItem('capa-lang'))return;
var have=%s,langs=navigator.languages||[navigator.language||'en'];
for(var i=0;i<langs.length;i++){
  var l=(langs[i]||'').toLowerCase(),p=l.split('-')[0],hit=null;
  if(p==='en')return;
  if(p==='zh')hit=/hant|-tw|-hk|-mo/.test(l)?'zh-hant':'zh-hans';
  else if(p==='pt')hit='pt-br';
  else if(have.indexOf(p)>=0)hit=p;
  if(hit){location.replace('/'+hit+location.pathname+location.search+location.hash);return;}
}}catch(e){}})();
</script>"""


ERRORS = """<script>
(function(){try{
var w=window,p=w.posthog=w.posthog||[];if(p.__SV)return;p._i=[];p.__SV=1;
var scrub=function(t,max){t=String(t||'')
.replace(/[A-Za-z0-9._%%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}/g,'[email]')
.replace(/\\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\\b/gi,'[id]')
.replace(/\\?[^\\s#"']*=[^\\s#"']*/g,'?[query]')
.replace(/\\+?\\d[\\d -]{8,}\\d/g,'[number]');return t.length>max?t.slice(0,max)+'\u2026':t;};
p._i.push([%s,{api_host:%s,persistence:'memory',autocapture:false,capture_pageview:false,capture_pageleave:false,
disable_session_recording:true,disable_surveys:true,advanced_disable_flags:true,capture_exceptions:true,
before_send:function(e){if(!e||e.event!=='$exception')return null;var q=e.properties||{};
['$current_url','$referrer','$initial_current_url','$initial_referrer','$session_entry_url','$session_entry_referrer'].forEach(function(k){if(typeof q[k]==='string')q[k]=q[k].split(/[?#]/)[0];});
(q.$exception_list||[]).forEach(function(x){if(!x)return;if(typeof x.value==='string')x.value=scrub(x.value,300);
((x.stacktrace||{}).frames||[]).forEach(function(f){if(f&&typeof f.filename==='string')f.filename=f.filename.split(/[?#]/)[0];if(f&&typeof f.abs_path==='string')f.abs_path=f.abs_path.split(/[?#]/)[0];});});
q.site='heycapa.com';return e;}},'posthog']);
var s=document.createElement('script');s.async=true;s.crossOrigin='anonymous';
s.src=%s;document.head.appendChild(s);
}catch(e){}})();
</script>"""


def errors_script():
    if not POSTHOG_KEY:
        return ""
    assets = POSTHOG_HOST.replace(".i.posthog.com", "-assets.i.posthog.com") + "/static/array.js"
    return ERRORS % (json.dumps(POSTHOG_KEY), json.dumps(POSTHOG_HOST), json.dumps(assets)) + "\n"


def page(mod, tag, prefix, locale, slug, title, desc, body, robots=None, og=None, og_alt=None):
    c = C[mod]
    og = og or f"og/{prefix or 'en'}.png"
    og_alt = og_alt or re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c["home"]["h1"])).strip()
    other_locales = "\n".join(f'<meta property="og:locale:alternate" content="{l}">' for m, _, _, l in LANGS if m != mod)
    # app-argument is the address as opened (query included), so "Open" in the banner lands on the same thing.
    itunes = (f'\n<meta name="apple-itunes-app" id="itunes-app" content="app-id={APP_STORE_ID}, app-argument={DOMAIN}{base(prefix)}{slug}">'
              f'\n<script>try{{document.getElementById("itunes-app").content="app-id={APP_STORE_ID}, app-argument={DOMAIN}"+location.pathname+location.search}}catch(e){{}}</script>'
              if APP_STORE_ID and slug != "404" else "")
    verify = "".join(
        f'<meta name="{k}" content="{v}">\n'
        for k, v in VERIFY.items()
        if v and (k == "naver-site-verification" or (slug == "" and mod == "en"))
    )
    url = f"{DOMAIN}{base(prefix)}{slug}"
    alternates = "\n".join(
        f'<link rel="alternate" hreflang="{t}" href="{DOMAIN}{base(p)}{slug}">' for _, t, p, _ in LANGS
    ) + f'\n<link rel="alternate" hreflang="x-default" href="{DOMAIN}/{slug}">'
    nav = "\n".join(
        f'      <a href="{base(prefix)}{s}"' + (' aria-current="page"' if s == slug else "") + f">{label}</a>"
        for s, label in zip(PAGES, c["nav"])
    )
    menu = "\n".join(
        f'        <li><a href="{base(p)}{slug}" hreflang="{t}" lang="{t}" data-lang="{p or "en"}"'
        + (' aria-current="true"' if m == mod else "") + f">{C[m]['language']}</a></li>"
        for m, t, p, _ in LANGS
    )
    footer_links = " ".join(f'<a href="{base(prefix)}{s}">{label}</a>' for s, label in zip(PAGES, c["nav"]))
    detect = DETECT % json.dumps([p for _, _, p, _ in LANGS if p]) if mod == "en" and slug != "404" else ""
    head_links = "" if slug == "404" else f'<link rel="canonical" href="{url}">\n{alternates}\n'
    robots_tag = f'<meta name="robots" content="{robots}">\n' if robots else ""
    return f"""<!doctype html>
<html lang="{tag}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{detect}
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{verify}{robots_tag}{head_links}<meta name="theme-color" content="#FCF3E9" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#1C1C1B" media="(prefers-color-scheme: dark)">
<link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32.png">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="stylesheet" href="/assets/styles.css">
{errors_script()}<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(c['name'])}">
<meta property="og:locale" content="{locale}">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
{other_locales}
<meta property="og:image" content="{DOMAIN}/assets/{og}">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(og_alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{DOMAIN}/assets/{og}">{itunes}
</head>
<body>
<a class="skip" href="#main">{c['skip']}</a>
<header class="site-header">
  <div class="wrap">
    <a class="brand" href="{base(prefix)}"><img src="/assets/icon-512.png" alt="" width="32" height="32"><span>{c['name']}</span></a>
    <details class="lang-menu">
      <summary aria-label="{esc(c['lang_label'])}: {esc(c['language'])}"><svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg><span>{c['language']}</span></summary>
      <ul>
{menu}
      </ul>
    </details>
    <nav class="nav">
{nav}
    </nav>
  </div>
</header>
<main id="main">
{body}
</main>
<footer class="site-footer">
  <div class="wrap">
    <span>{c['footer']}</span>
    <nav>{footer_links} <a href="mailto:{EMAIL}">{EMAIL}</a></nav>
  </div>
</footer>
<script>
document.querySelectorAll('.lang-menu a[data-lang]').forEach(function(a){{a.addEventListener('click',function(){{try{{localStorage.setItem('capa-lang',a.dataset.lang)}}catch(e){{}}}})}});
document.addEventListener('click',function(e){{var d=document.querySelector('.lang-menu');if(d&&d.open&&!d.contains(e.target))d.open=false}});
document.addEventListener('keydown',function(e){{var d=document.querySelector('.lang-menu');if(e.key==='Escape'&&d&&d.open){{d.open=false;d.querySelector('summary').focus()}}}});
</script>
</body>
</html>
"""


def phones(c):
    a = [esc(x) for x in c["home"]["alts"]]
    return f"""      <div class="phones">
        <figure class="phone"><img class="shot-light" src="/assets/screens/light-home.jpg" width="603" height="1311" fetchpriority="high" alt="{a[0]}"><img class="shot-dark" src="/assets/screens/dark-home.jpg" width="603" height="1311" alt="{a[0]}"></figure>
        <figure class="phone"><img class="shot-light" src="/assets/screens/light-result.jpg" width="603" height="1311" alt="{a[1]}"><img class="shot-dark" src="/assets/screens/dark-result.jpg" width="603" height="1311" alt="{a[1]}"></figure>
      </div>"""


def home(mod, tag, prefix):
    c = C[mod]
    h = c["home"]
    kinds = "\n".join(f'        <div class="kind"><h3>{k}</h3><p>{v}</p></div>' for k, v in h["kinds"])
    steps = "\n".join(f"        <li><h3>{k}</h3><p>{v}</p></li>" for k, v in h["steps"])
    facts = "\n".join(f"        <p><strong>{k}</strong>{fill(v, c, prefix, h['privacy_link'])}</p>" for k, v in h["fact_items"])
    home_url = f"{DOMAIN}{base(prefix)}"
    ld = json.dumps({"@context": "https://schema.org", "@graph": [
        {"@type": "Organization", "@id": f"{DOMAIN}/#org", "name": "Sablers", "url": f"{DOMAIN}/",
         "logo": f"{DOMAIN}/assets/icon-512.png", "email": EMAIL,
         "contactPoint": {"@type": "ContactPoint", "contactType": "customer support", "email": EMAIL,
                          "availableLanguage": [t for _, t, _, _ in LANGS]}},
        {"@type": "WebSite", "@id": f"{DOMAIN}/#site", "name": c["name"], "alternateName": "Capa: AI Photo Studio",
         "url": home_url, "inLanguage": tag, "publisher": {"@id": f"{DOMAIN}/#org"}},
        {"@type": "MobileApplication", "@id": f"{DOMAIN}/#app", "name": "Capa: AI Photo Studio", "alternateName": c["name"],
         "url": home_url, "image": f"{DOMAIN}/assets/icon-512.png", "screenshot": f"{DOMAIN}/assets/screens/light-home.jpg",
         "description": h["desc"], "operatingSystem": "iOS, Android", "applicationCategory": "PhotographyApplication",
         "inLanguage": [t for _, t, _, _ in LANGS], "isAccessibleForFree": True,
         "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
         "featureList": [re.sub(r"<[^>]+>", "", html.unescape(k)) for k, _ in h["kinds"]],
         "publisher": {"@id": f"{DOMAIN}/#org"}},
    ]}, ensure_ascii=False)
    return f"""  <script type="application/ld+json">{ld}</script>
  <section class="hero" aria-labelledby="hero-title">
    <div class="wrap">
      <div>
        <span class="eyebrow">{h['eyebrow']}</span>
        <h1 id="hero-title">{h['h1']}</h1>
        <p class="lead">{h['lead']}</p>
        <div class="cta-row">
          <a class="btn btn-primary" href="{base(prefix)}app/">{h['cta'][0]}</a>
          <a class="btn btn-ghost" href="#what">{h['cta'][1]}</a>
        </div>
        <p class="note">{h['note']}</p>
      </div>
{phones(c)}
    </div>
  </section>

  <section class="section" id="what" aria-labelledby="what-title">
    <div class="wrap">
      <div class="section-head">
        <span class="eyebrow">{h['what'][0]}</span>
        <h2 id="what-title">{h['what'][1]}</h2>
        <p>{h['what'][2]}</p>
      </div>
      <div class="kinds">
{kinds}
      </div>
    </div>
  </section>

  <section class="section" aria-labelledby="how-title">
    <div class="wrap">
      <div class="section-head"><span class="eyebrow">{h['how'][0]}</span><h2 id="how-title">{h['how'][1]}</h2></div>
      <ol class="steps">
{steps}
      </ol>
    </div>
  </section>

  <section class="section" aria-labelledby="facts-title">
    <div class="wrap">
      <div class="section-head"><span class="eyebrow">{h['facts'][0]}</span><h2 id="facts-title">{h['facts'][1]}</h2></div>
      <div class="facts">
{facts}
      </div>
    </div>
  </section>"""


def support(mod, prefix):
    c = C[mod]
    s = c["support"]
    faq = "\n".join(
        f"        <details><summary>{q}</summary><p>{fill(a, c, prefix, s['privacy_link'])}</p></details>" for q, a in s["faq"]
    )
    ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": LANG_TAG[mod], "mainEntity": [
        {"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(fill(a, c, prefix, s["privacy_link"]))}}
        for q, a in s["faq"]]}, ensure_ascii=False)
    return f"""  <script type="application/ld+json">{ld}</script>
  <section class="doc">
    <div class="wrap">
      <h1>{s['h1']}</h1>
      <p class="meta">{s['meta']}</p>
      <div class="contact">
        <p><strong>{s['email']}</strong> <a href="mailto:{EMAIL}">{EMAIL}</a></p>
        <p>{s['email_note']}</p>
      </div>
      <h2 id="beta">{s['beta'][0]}</h2>
      <p>{s['beta'][1]}</p>
      <h2>{s['faq_h']}</h2>
      <div class="faq">
{faq}
      </div>
    </div>
  </section>"""


def block(text):
    """A legal section body: plain text, a leading list, or text with a list inside."""
    text = text.replace("{email}", EMAIL)
    if text.startswith("<ul"):
        return text
    if "<ul>" in text:
        before, rest = text.split("<ul>", 1)
        items, after = rest.split("</ul>", 1)
        return f"<p>{before}</p><ul>{items}</ul>" + (f"<p>{after}</p>" if after.strip() else "")
    return f"<p>{text}</p>"


def legal(mod, key):
    c = C[mod]
    d = c[key]
    out = [f"      <h1>{d['h1']}</h1>", f"      <p class=\"meta\">{c['updated']}{SEP.get(mod, ': ')}{c['date']}</p>", f"      <p>{d['intro']}</p>"]
    if "table" in d:
        head, *rows = d["table"]
        ths = "".join(f'<th scope="col">{x}</th>' for x in head)
        trs = "\n".join("          <tr>" + "".join(f"<td>{x}</td>" for x in r) + "</tr>" for r in rows)
        out.append(f"""      <h2>{d['table_h']}</h2>
      <div class="table-wrap"><table>
        <thead><tr>{ths}</tr></thead>
        <tbody>
{trs}
        </tbody>
      </table></div>
      <p>{d['after_table']}</p>""")
    # A third item is the heading's id, the same in every language, for links from outside
    # (Google Play's account deletion URL is /privacy/#deleting-your-account).
    for h, b, *anchor in d["sections"]:
        attr = f' id="{anchor[0]}"' if anchor else ""
        out.append(f"      <h2{attr}>{h}</h2>\n      {block(b)}")
    return '  <section class="doc">\n    <div class="wrap">\n' + "\n".join(out) + "\n    </div>\n  </section>"


def write(rel, text):
    path = ROOT / rel / "index.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


for mod, tag, prefix, locale in LANGS:
    c = C[mod]
    d = f"{prefix}/" if prefix else ""
    write(d, page(mod, tag, prefix, locale, "", c["home"]["title"], c["home"]["desc"], home(mod, tag, prefix)))
    write(d + "support", page(mod, tag, prefix, locale, "support/", c["support"]["title"], c["support"]["desc"], support(mod, prefix)))
    write(d + "privacy", page(mod, tag, prefix, locale, "privacy/", c["privacy"]["title"], c["privacy"]["desc"], legal(mod, "privacy")))
    write(d + "terms", page(mod, tag, prefix, locale, "terms/", c["terms"]["title"], c["terms"]["desc"], legal(mod, "terms")))

# Invite links from the app: /invite/?code=ABC123 (English; the language detector forwards to
# /ko/invite/?code=… etc.). The code is read in the browser; nothing is sent anywhere.
INVITE = {
    "en": ("You're invited to Capa", "Your friend invited you to Capa, the AI photo studio you just chat with. Join with this code and make your first photo: you both get 50 credits.", "Invite code", "Copy code", "Copied!", "Open in Capa", "Get Capa", ["Get Capa on your phone.", "Open the invite in Capa, or paste the code in Profile › Invite friends.", "Make your first photo: 50 credits each."], "This invite link has no code. Ask your friend to send it again."),
    "ko": ("카파에 초대받았어요", "친구가 대화만 하면 사진을 만들어 주는 AI 사진 스튜디오 카파에 초대했어요. 이 코드로 시작해서 첫 사진을 만들면 둘 다 50 크레딧을 받아요.", "초대 코드", "코드 복사", "복사했어요!", "카파에서 열기", "카파 받기", ["휴대폰에 카파를 설치해요.", "카파에서 초대를 열거나, 프로필 › 친구 초대에 코드를 붙여 넣어요.", "첫 사진을 만들면 둘 다 50 크레딧."], "초대 코드가 없는 링크예요. 친구에게 다시 보내 달라고 해 주세요."),
    "ja": ("カパに招待されました", "友だちが、話すだけで写真を作れるAIフォトスタジオ「カパ」に招待してくれました。このコードで始めて初めての写真を作ると、2人とも50クレジットもらえます。", "招待コード", "コードをコピー", "コピーしました！", "カパで開く", "カパを入手", ["スマートフォンにカパを入れます。", "カパで招待を開くか、プロフィール › 友だちを招待 にコードを貼り付けます。", "初めての写真を作ると2人とも50クレジット。"], "このリンクには招待コードがありません。友だちにもう一度送ってもらってください。"),
    "zh_hans": ("你被邀请使用卡帕", "好友邀请你使用卡帕：一个聊聊天就能做照片的 AI 照相馆。用这个邀请码加入并做出第一张照片，你们各得 50 点数。", "邀请码", "复制邀请码", "已复制！", "在卡帕中打开", "获取卡帕", ["在手机上安装卡帕。", "在卡帕中打开邀请，或在“我的 › 邀请好友”粘贴邀请码。", "做出第一张照片，各得 50 点数。"], "这个链接没有邀请码，请让好友再发一次。"),
    "zh_hant": ("你受邀使用卡帕", "好友邀請你使用卡帕：聊聊天就能做照片的 AI 照相館。用這個邀請碼加入並做出第一張照片，你們各得 50 點數。", "邀請碼", "複製邀請碼", "已複製！", "在卡帕中開啟", "取得卡帕", ["在手機上安裝卡帕。", "在卡帕中開啟邀請，或在「個人檔案 › 邀請好友」貼上邀請碼。", "做出第一張照片，各得 50 點數。"], "這個連結沒有邀請碼，請好友再傳一次。"),
    "es": ("Te invitaron a Capa", "Un amigo te invitó a Capa, el estudio de fotos con IA con el que solo charlas. Únete con este código y haz tu primera foto: ambos reciben 50 créditos.", "Código de invitación", "Copiar código", "¡Copiado!", "Abrir en Capa", "Obtener Capa", ["Instala Capa en tu móvil.", "Abre la invitación en Capa o pega el código en Perfil › Invitar amigos.", "Haz tu primera foto: 50 créditos cada uno."], "Este enlace no tiene código. Pide a tu amigo que lo envíe de nuevo."),
    "fr": ("Vous êtes invité sur Capa", "Un ami vous invite sur Capa, le studio photo IA avec qui il suffit de discuter. Rejoignez-le avec ce code et faites votre première photo : vous recevez chacun 50 crédits.", "Code d'invitation", "Copier le code", "Copié !", "Ouvrir dans Capa", "Obtenir Capa", ["Installez Capa sur votre téléphone.", "Ouvrez l'invitation dans Capa, ou collez le code dans Profil › Inviter des amis.", "Faites votre première photo : 50 crédits chacun."], "Ce lien n'a pas de code. Demandez à votre ami de le renvoyer."),
    "de": ("Du bist zu Capa eingeladen", "Ein Freund lädt dich zu Capa ein, dem KI-Fotostudio, mit dem du einfach chattest. Starte mit diesem Code und mach dein erstes Foto: Ihr bekommt beide 50 Credits.", "Einladungscode", "Code kopieren", "Kopiert!", "In Capa öffnen", "Capa holen", ["Installiere Capa auf deinem Smartphone.", "Öffne die Einladung in Capa oder füge den Code unter Profil › Freunde einladen ein.", "Mach dein erstes Foto: je 50 Credits."], "Dieser Link hat keinen Code. Bitte deinen Freund, ihn noch einmal zu schicken."),
    "pt_br": ("Você foi convidado para a Capa", "Um amigo convidou você para a Capa, o estúdio de fotos com IA em que você só conversa. Entre com este código e faça sua primeira foto: vocês dois ganham 50 créditos.", "Código de convite", "Copiar código", "Copiado!", "Abrir na Capa", "Baixar a Capa", ["Instale a Capa no seu celular.", "Abra o convite na Capa ou cole o código em Perfil › Convidar amigos.", "Faça a primeira foto: 50 créditos para cada um."], "Este link não tem código. Peça ao seu amigo para enviar de novo."),
}


def invite(mod, prefix):
    title, lead, code, copy, copied, open_, get, steps, missing = INVITE[mod]
    get_url = f"{base(prefix)}app/"
    lis = "".join(f"<li>{esc(t)}</li>" for t in steps)
    return f"""  <section class="doc invite" aria-labelledby="invite-title">
    <div class="wrap">
      <img src="/assets/icon-512.png" alt="" width="72" height="72" class="invite-icon">
      <h1 id="invite-title">{esc(title)}</h1>
      <p class="lead">{esc(lead)}</p>
      <div class="invite-code" id="invite-box">
        <span class="invite-label">{esc(code)}</span>
        <strong id="invite-code">——————</strong>
        <button class="btn btn-ghost" type="button" id="invite-copy">{esc(copy)}</button>
      </div>
      <p class="note" id="invite-missing" hidden>{esc(missing)}</p>
      <div class="cta-row">
        <a class="btn btn-primary" id="invite-open" href="capa://invite">{esc(open_)}</a>
        <a class="btn btn-ghost" id="invite-get" href="{get_url}">{esc(get)}</a>
      </div>
      <ol class="invite-steps">{lis}</ol>
    </div>
  </section>
  <script>
  (function () {{
    var copy = {json.dumps(copy, ensure_ascii=False)}, copied = {json.dumps(copied, ensure_ascii=False)};
    var code = (new URLSearchParams(location.search).get("code") || "").toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, 12);
    if (!code) {{
      document.getElementById("invite-box").hidden = true;
      document.getElementById("invite-open").hidden = true;
      document.getElementById("invite-missing").hidden = false;
      return;
    }}
    document.getElementById("invite-code").textContent = code;
    document.getElementById("invite-open").href = "capa://invite?code=" + encodeURIComponent(code);
    // Switching language keeps the code.
    document.querySelectorAll(".lang-menu a[data-lang]").forEach(function (a) {{ a.href += location.search; }});
    var btn = document.getElementById("invite-copy");
    function put() {{ return navigator.clipboard ? navigator.clipboard.writeText(code) : Promise.reject(); }}
    btn.addEventListener("click", function () {{
      put().then(function () {{ btn.textContent = copied; setTimeout(function () {{ btn.textContent = copy; }}, 1600); }}, function () {{}});
    }});
    // Leaving for the store: copy this link, so the app picks it up on first launch (a Paste button on Home;
    // it also pastes in Enter a code), and hand it to /app/ for the Play Store install referrer.
    var link = "https://www.heycapa.com" + location.pathname + "?code=" + encodeURIComponent(code);
    var get = document.getElementById("invite-get");
    get.href += "?link=" + encodeURIComponent(link);
    get.addEventListener("click", function () {{
      if (navigator.clipboard) navigator.clipboard.writeText(link).catch(function () {{}});
    }});
  }})();
  </script>"""


for mod, tag, prefix, locale in LANGS:
    d = f"{prefix}/" if prefix else ""
    title, lead = INVITE[mod][0], INVITE[mod][1]
    write(d + "invite", page(mod, tag, prefix, locale, "invite/", f"{title} · {C[mod]['name']}", lead, invite(mod, prefix),
                             robots="noindex", og=f"og/invite-{prefix or 'en'}.png", og_alt=title))

# Code links from the app: /code/?code=SPRING-50 opens Profile › Enter code in Capa with the code filled in
# (capa://redeem?code=…). Same shape as the invite page; promo codes and invite codes both work there.
CODE = {
    "en": ("You've got a Capa code", "Enter this code in Capa, the AI photo studio you just chat with, to get credits or a gift.", "Code", "Copy code", "Copied!", "Enter in Capa", "Get Capa", ["Get Capa on your phone.", "Tap Enter in Capa, or paste the code in Profile › Enter code.", "Tap Redeem and it's yours."], "This link has no code. Ask for it to be sent again."),
    "ko": ("카파 코드가 도착했어요", "대화만 하면 사진을 만들어 주는 AI 사진 스튜디오 카파에서 이 코드를 등록하면 크레딧이나 선물을 받아요.", "코드", "코드 복사", "복사했어요!", "카파에서 등록하기", "카파 받기", ["휴대폰에 카파를 설치해요.", "카파에서 등록하기를 누르거나, 프로필 › 코드 입력에 코드를 붙여 넣어요.", "등록을 누르면 바로 받아요."], "코드가 없는 링크예요. 다시 보내 달라고 해 주세요."),
    "ja": ("カパのコードが届きました", "話すだけで写真を作れるAIフォトスタジオ「カパ」でこのコードを登録すると、クレジットやプレゼントがもらえます。", "コード", "コードをコピー", "コピーしました！", "カパで登録", "カパを入手", ["スマートフォンにカパを入れます。", "「カパで登録」をタップするか、プロフィール › コードを入力 にコードを貼り付けます。", "登録をタップすればすぐに受け取れます。"], "このリンクにはコードがありません。もう一度送ってもらってください。"),
    "zh_hans": ("你收到了一个卡帕兑换码", "在卡帕（聊聊天就能做照片的 AI 照相馆）中兑换这个码，即可获得点数或礼物。", "兑换码", "复制兑换码", "已复制！", "在卡帕中兑换", "获取卡帕", ["在手机上安装卡帕。", "点“在卡帕中兑换”，或在“我的 › 输入兑换码”粘贴。", "点兑换，马上到账。"], "这个链接没有兑换码，请让对方再发一次。"),
    "zh_hant": ("你收到一組卡帕兌換碼", "在卡帕（聊聊天就能做照片的 AI 照相館）中兌換這組碼，就能獲得點數或禮物。", "兌換碼", "複製兌換碼", "已複製！", "在卡帕中兌換", "取得卡帕", ["在手機上安裝卡帕。", "點「在卡帕中兌換」，或在「個人檔案 › 輸入兌換碼」貼上。", "點兌換，馬上入帳。"], "這個連結沒有兌換碼，請對方再傳一次。"),
    "es": ("Tienes un código de Capa", "Canjea este código en Capa, el estudio de fotos con IA con el que solo charlas, y recibe créditos o un regalo.", "Código", "Copiar código", "¡Copiado!", "Canjear en Capa", "Obtener Capa", ["Instala Capa en tu móvil.", "Toca Canjear en Capa o pega el código en Perfil › Introducir código.", "Toca Canjear y listo."], "Este enlace no tiene código. Pide que te lo envíen de nuevo."),
    "fr": ("Vous avez reçu un code Capa", "Utilisez ce code dans Capa, le studio photo IA avec qui il suffit de discuter, pour recevoir des crédits ou un cadeau.", "Code", "Copier le code", "Copié !", "Utiliser dans Capa", "Obtenir Capa", ["Installez Capa sur votre téléphone.", "Touchez Utiliser dans Capa, ou collez le code dans Profil › Saisir un code.", "Touchez Valider : c'est à vous."], "Ce lien n'a pas de code. Demandez qu'on vous le renvoie."),
    "de": ("Du hast einen Capa-Code", "Löse diesen Code in Capa ein, dem KI-Fotostudio, mit dem du einfach chattest, und hol dir Credits oder ein Geschenk.", "Code", "Code kopieren", "Kopiert!", "In Capa einlösen", "Capa holen", ["Installiere Capa auf deinem Smartphone.", "Tippe auf In Capa einlösen oder füge den Code unter Profil › Code eingeben ein.", "Auf Einlösen tippen, fertig."], "Dieser Link hat keinen Code. Lass ihn dir noch einmal schicken."),
    "pt_br": ("Você recebeu um código da Capa", "Resgate este código na Capa, o estúdio de fotos com IA em que você só conversa, e ganhe créditos ou um presente.", "Código", "Copiar código", "Copiado!", "Resgatar na Capa", "Baixar a Capa", ["Instale a Capa no seu celular.", "Toque em Resgatar na Capa ou cole o código em Perfil › Inserir código.", "Toque em Resgatar e pronto."], "Este link não tem código. Peça para enviarem de novo."),
}


def code_page(mod, prefix):
    title, lead, label, copy, copied, open_, get, steps, missing = CODE[mod]
    get_url = f"{base(prefix)}app/"
    lis = "".join(f"<li>{esc(t)}</li>" for t in steps)
    return f"""  <section class="doc invite code-page" aria-labelledby="code-title">
    <div class="wrap">
      <img src="/assets/icon-512.png" alt="" width="72" height="72" class="invite-icon">
      <h1 id="code-title">{esc(title)}</h1>
      <p class="lead">{esc(lead)}</p>
      <div class="invite-code" id="code-box">
        <span class="invite-label">{esc(label)}</span>
        <strong id="code-value">——————</strong>
        <button class="btn btn-ghost" type="button" id="code-copy">{esc(copy)}</button>
      </div>
      <p class="note" id="code-missing" hidden>{esc(missing)}</p>
      <div class="cta-row">
        <a class="btn btn-primary" id="code-open" href="capa://redeem">{esc(open_)}</a>
        <a class="btn btn-ghost" id="code-get" href="{get_url}">{esc(get)}</a>
      </div>
      <ol class="invite-steps">{lis}</ol>
    </div>
  </section>
  <script>
  (function () {{
    var copy = {json.dumps(copy, ensure_ascii=False)}, copied = {json.dumps(copied, ensure_ascii=False)};
    // Only a whole, well-formed code is used; anything else shows the missing-code note.
    var raw = (new URLSearchParams(location.search).get("code") || "").trim();
    var code = /^[A-Za-z0-9-]{{4,20}}$/.test(raw) ? raw.toUpperCase() : "";
    if (!code) {{
      document.getElementById("code-box").hidden = true;
      document.getElementById("code-open").hidden = true;
      document.getElementById("code-missing").hidden = false;
      return;
    }}
    document.getElementById("code-value").textContent = code;
    document.getElementById("code-open").href = "capa://redeem?code=" + encodeURIComponent(code);
    document.querySelectorAll(".lang-menu a[data-lang]").forEach(function (a) {{ a.href += location.search; }});
    var btn = document.getElementById("code-copy");
    function put() {{ return navigator.clipboard ? navigator.clipboard.writeText(code) : Promise.reject(); }}
    btn.addEventListener("click", function () {{
      put().then(function () {{ btn.textContent = copied; setTimeout(function () {{ btn.textContent = copy; }}, 1600); }}, function () {{}});
    }});
    // Leaving for the store: copy this link, so the app picks it up on first launch (a Paste button on Home;
    // it also pastes in Enter a code), and hand it to /app/ for the Play Store install referrer.
    var link = "https://www.heycapa.com" + location.pathname + "?code=" + encodeURIComponent(code);
    var get = document.getElementById("code-get");
    get.href += "?link=" + encodeURIComponent(link);
    get.addEventListener("click", function () {{
      if (navigator.clipboard) navigator.clipboard.writeText(link).catch(function () {{}});
    }});
  }})();
  </script>"""


for mod, tag, prefix, locale in LANGS:
    d = f"{prefix}/" if prefix else ""
    title, lead = CODE[mod][0], CODE[mod][1]
    write(d + "code", page(mod, tag, prefix, locale, "code/", f"{title} · {C[mod]['name']}", lead, code_page(mod, prefix),
                           robots="noindex", og=f"og/{prefix or 'en'}.png", og_alt=title))

# /app/: one link for "get the app". With Capa installed the link opens the app (universal link / App Link);
# without it this page sends iPhones to the App Store and Android phones to Google Play, with ?link= (an
# invite or code link) passed on as Play's install referrer. Desktops see the buttons.
APP = {
    "en": ("Get Capa", "The AI photo studio you just chat with: profile, ID and pet photos.", "Download on the App Store", "Get it on Google Play", "Capa is coming to the App Store soon. You can try the beta now.", "About the beta", "Capa for Android is coming soon."),
    "ko": ("카파 받기", "대화만 하면 프로필·증명·반려동물 사진을 만들어 주는 AI 사진 스튜디오예요.", "App Store에서 받기", "Google Play에서 받기", "카파는 곧 App Store에 나와요. 지금은 베타로 써 볼 수 있어요.", "베타 안내 보기", "안드로이드용 카파도 곧 나와요."),
    "ja": ("カパを入手", "話すだけでプロフィール・証明・ペットの写真を作れるAIフォトスタジオです。", "App Storeからダウンロード", "Google Playで手に入れよう", "カパはまもなくApp Storeに登場します。今はベータ版を試せます。", "ベータ版について", "Android版カパもまもなく登場します。"),
    "zh_hans": ("获取卡帕", "聊聊天就能做头像、证件照和宠物照的 AI 照相馆。", "在 App Store 下载", "在 Google Play 获取", "卡帕即将登陆 App Store，现在可以先试用测试版。", "了解测试版", "安卓版卡帕也即将推出。"),
    "zh_hant": ("取得卡帕", "聊聊天就能做大頭照、證件照和寵物照的 AI 照相館。", "在 App Store 下載", "在 Google Play 取得", "卡帕即將登上 App Store，現在可以先試用測試版。", "了解測試版", "Android 版卡帕也即將推出。"),
    "es": ("Obtener Capa", "El estudio de fotos con IA con el que solo charlas: fotos de perfil, de carnet y de mascotas.", "Descargar en el App Store", "Disponible en Google Play", "Capa llegará pronto al App Store. Ya puedes probar la beta.", "Sobre la beta", "Capa para Android llegará pronto."),
    "fr": ("Obtenir Capa", "Le studio photo IA avec qui il suffit de discuter : photos de profil, d'identité et d'animaux.", "Télécharger dans l'App Store", "Disponible sur Google Play", "Capa arrive bientôt sur l'App Store. Vous pouvez déjà essayer la bêta.", "À propos de la bêta", "Capa pour Android arrive bientôt."),
    "de": ("Capa holen", "Das KI-Fotostudio, mit dem du einfach chattest: Profil-, Pass- und Haustierfotos.", "Laden im App Store", "Jetzt bei Google Play", "Capa kommt bald in den App Store. Die Beta kannst du schon jetzt testen.", "Zur Beta", "Capa für Android kommt bald."),
    "pt_br": ("Baixar a Capa", "O estúdio de fotos com IA em que você só conversa: fotos de perfil, de documento e de pets.", "Baixar na App Store", "Disponível no Google Play", "A Capa chega em breve à App Store. Você já pode testar o beta.", "Sobre o beta", "A Capa para Android chega em breve."),
}


def app_page(mod, prefix):
    title, lead, ios, android, soon, beta, android_soon = APP[mod]
    ios_btn = (f'<a class="btn btn-primary" id="get-ios" href="{APP_STORE_URL}">{esc(ios)}</a>' if APP_STORE_LIVE
               else f'<a class="btn btn-{"ghost" if PLAY_LIVE else "primary"}" href="{base(prefix)}support/#beta">{esc(beta)}</a>')
    play_btn = f'<a class="btn btn-{"ghost" if APP_STORE_LIVE else "primary"}" id="get-play" href="https://play.google.com/store/apps/details?id={PLAY_PACKAGE}">{esc(android)}</a>' if PLAY_LIVE else ""
    # The store that is live comes first; with both live, the App Store does.
    buttons = "\n        ".join(b for b in ((ios_btn, play_btn) if APP_STORE_LIVE else (play_btn, ios_btn)) if b)
    notes = "".join(f'\n      <p class="note">{esc(t)}</p>' for t, on in ((soon, not APP_STORE_LIVE), (android_soon, not PLAY_LIVE)) if on)
    return f"""  <section class="doc invite app-page" aria-labelledby="app-title">
    <div class="wrap">
      <img src="/assets/icon-512.png" alt="" width="72" height="72" class="invite-icon">
      <h1 id="app-title">{esc(title)}</h1>
      <p class="lead">{esc(lead)}</p>
      <div class="cta-row">
        {buttons}
      </div>{notes}
    </div>
  </section>
  <script>
  (function () {{
    var storeLive = {json.dumps(APP_STORE_LIVE)}, playLive = {json.dumps(PLAY_LIVE)};
    // Only our own invite/code links are passed on.
    var link = new URLSearchParams(location.search).get("link") || "";
    if (!/^https:\\/\\/www\\.heycapa\\.com\\/([a-z]{{2}}(-[a-z]{{2,4}})?\\/)?(invite|code)\\/\\?code=[A-Za-z0-9-]{{1,20}}$/.test(link)) link = "";
    var play = "https://play.google.com/store/apps/details?id={PLAY_PACKAGE}" + (link ? "&referrer=" + encodeURIComponent("link=" + link) : "");
    var p = document.getElementById("get-play");
    if (p) p.href = play;
    var ua = navigator.userAgent || "";
    var ios = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
    if (ios && storeLive) location.replace({json.dumps(APP_STORE_URL)});
    else if (/Android/.test(ua) && playLive) location.replace(play);
    document.querySelectorAll(".lang-menu a[data-lang]").forEach(function (a) {{ a.href += location.search; }});
  }})();
  </script>"""


for mod, tag, prefix, locale in LANGS:
    d = f"{prefix}/" if prefix else ""
    title, lead = APP[mod][0], APP[mod][1]
    write(d + "app", page(mod, tag, prefix, locale, "app/", f"{title} · {C[mod]['name']}", lead, app_page(mod, prefix),
                          robots="noindex", og=f"og/{prefix or 'en'}.png", og_alt=title))

# Universal links (iOS): served at /.well-known/apple-app-site-association, no extension, no redirect. Only
# www.heycapa.com can carry it: GitHub Pages answers the apex heycapa.com with a 301 to www, and Apple does not
# follow redirects for this file. So links to share always start with https://www.heycapa.com/.
WELL_KNOWN = ROOT / ".well-known"
WELL_KNOWN.mkdir(exist_ok=True)
components = []
for path in APP_LINK_PATHS:
    components += [{"/": f"/{path}", "comment": f"/{path}"}, {"/": f"/{path}/*"}, {"/": f"/*/{path}"}, {"/": f"/*/{path}/*"}]
for c in components:
    c.pop("comment", None)
(WELL_KNOWN / "apple-app-site-association").write_text(json.dumps({
    "applinks": {"details": [{"appIDs": [APPLE_APP_ID], "components": components}]},
}, indent=2) + "\n", encoding="utf-8")
# Android App Links: written once the signing certificate fingerprints are known.
assetlinks = WELL_KNOWN / "assetlinks.json"
if ANDROID_CERT_SHA256:
    assetlinks.write_text(json.dumps([{
        "relation": ["delegate_permission/common.handle_all_urls"],
        "target": {"namespace": "android_app", "package_name": PLAY_PACKAGE, "sha256_cert_fingerprints": ANDROID_CERT_SHA256},
    }], indent=2) + "\n", encoding="utf-8")
elif assetlinks.exists():
    assetlinks.unlink()

# One 404 page for every language: GitHub Pages serves /404.html for every miss.
nf = "\n".join(
    f'      <div lang="{t}"><h2>{C[m]["notfound"][0]}</h2><p>{C[m]["notfound"][1]} <a href="{base(p)}">{C[m]["notfound"][2]}</a></p></div>'
    for m, t, p, _ in LANGS
)
(ROOT / "404.html").write_text(
    page("en", "en", "", "en_US", "404", "Page not found · Capa", "Page not found.",
         f'  <section class="doc notfound">\n    <div class="wrap">\n{nf}\n    </div>\n  </section>', robots="noindex"),
    encoding="utf-8",
)

urls = []
for slug in PAGES:
    alts = "".join(f'<xhtml:link rel="alternate" hreflang="{t}" href="{DOMAIN}{base(p)}{slug}"/>' for _, t, p, _ in LANGS)
    for _, _, prefix, _ in LANGS:
        urls.append(f"  <url><loc>{DOMAIN}{base(prefix)}{slug}</loc><lastmod>{TODAY}</lastmod>{alts}</url>")
(ROOT / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
    + "\n".join(urls) + "\n</urlset>\n", encoding="utf-8")
# Everyone may crawl. The AI search and answer crawlers are named so it is plain that they are welcome.
AI_BOTS = ["OAI-SearchBot", "ChatGPT-User", "GPTBot", "PerplexityBot", "Perplexity-User", "Claude-SearchBot",
           "Claude-User", "ClaudeBot", "Google-Extended", "Applebot-Extended", "Applebot", "Bingbot", "Yeti",
           "DuckAssistBot", "MistralAI-User", "Meta-ExternalAgent"]
(ROOT / "robots.txt").write_text(
    "User-agent: *\nAllow: /\n\n" + "".join(f"User-agent: {b}\n" for b in AI_BOTS) + "Allow: /\n\n"
    + f"Sitemap: {DOMAIN}/sitemap.xml\n", encoding="utf-8")

# llms.txt (llmstxt.org): a plain summary for AI assistants, built from the English copy.
en = C["en"]
lines = [f"# Capa: AI Photo Studio", "", f"> {plain(en['home']['desc'])}", "",
         plain(en["home"]["lead"]), "", "## What Capa makes", ""]
lines += [f"- {plain(k)}: {plain(v)}" for k, v in en["home"]["kinds"]]
lines += ["", "## How it works", ""] + [f"{i}. {plain(k)}: {plain(v)}" for i, (k, v) in enumerate(en["home"]["steps"], 1)]
lines += ["", "## Questions", ""]
lines += [f"- **{plain(q)}** {plain(fill(a, en, '', en['support']['privacy_link']))}" for q, a in en["support"]["faq"]]
lines += ["", "## Pages", "",
          f"- [Home]({DOMAIN}/): what Capa is", f"- [Support]({DOMAIN}/support/): help, beta, contact",
          f"- [Privacy policy]({DOMAIN}/privacy/)", f"- [Terms of use]({DOMAIN}/terms/)",
          "", "## Other languages", ""]
lines += [f"- [{C[m]['language']}]({DOMAIN}{base(p)})" for m, _, p, _ in LANGS[1:]]
lines += ["", "## Contact", "", f"- Email: {EMAIL}", "- Publisher: Sablers", ""]
(ROOT / "llms.txt").write_text("\n".join(lines), encoding="utf-8")
(ROOT / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY, encoding="utf-8")
(ROOT / "CNAME").write_text("www.heycapa.com\n", encoding="utf-8")
print("built", len(urls), "pages in", len(LANGS), "languages")
