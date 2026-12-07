#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build.py - Bhubaneswar Security & Safety Index (zero-dependency, Python 3 stdlib only)
Reads data.csv -> writes dist/ (10,000 landing pages + hubs + homepage + sitemaps + Netlify files).
Run:  python3 build.py
"""
import csv
import hashlib
import html
import json
import os
import random
import re
import shutil
import threading
import urllib.request
import datetime

# ----------------------------------------------------------------- LOCKED CONFIG
DOMAIN = "https://bbsr-security.netlify.app"
SITE_NAME = ("Bhubaneswar Security & Safety Index – Verified Guards, Event Bouncers, "
             "Fire Safety & Biometric Access")
SHORT_NAME = "Bhubaneswar Security & Safety Index"
INDEXNOW_KEY = "7eb957f3545445daae0adcbab99f28df"
EMPIRE_WA = "919876543210"
COUPON = "VIP500SECURE"
OUT = "dist"
CHUNK = 4000
N_LOCALITY_HUBS = 50
N_PINCODE_HUBS = 25

SISTERS = ["bbsr-property", "bbsr-ivfclinic", "bbsr-borewell", "bbsr-studyabroad", "bbsr-logistics",
           "bbsr-legalca", "bbsr-fitness", "bbsr-homefix", "bbsr-dentalcare", "bbsr-pgfinder",
           "bbsr-packers", "bbsr-interiors", "bbsr-catering", "bbsr-petcare", "bbsr-tuition",
           "bbsr-photography", "bbsr-driving", "bbsr-eventplanner", "bbsr-travel"]

TODAY = datetime.date.today()
TODAY_ISO = TODAY.isoformat()
TODAY_HUMAN = TODAY.strftime("%d %B %Y").lstrip("0")
MONTH_YEAR = TODAY.strftime("%B %Y")

esc = html.escape


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")


def digits(s):
    return re.sub(r"\D", "", s or "")


def jdump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


# ----------------------------------------------------------------- STATIC ASSETS
CSS = """
*{box-sizing:border-box}body{margin:0;font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#111827;background:#f8fafc;padding-bottom:76px}
a{color:#15803d}.w{max-width:860px;margin:0 auto;padding:0 14px}
header.top{background:#fff;border-bottom:1px solid #e5e7eb;padding:10px 0}header.top a{font-weight:700;text-decoration:none;color:#14532d}
h1{font-size:1.55rem;line-height:1.25;margin:.8rem 0 .5rem}h2{font-size:1.2rem;margin:1.4rem 0 .5rem}
.badge{display:inline-block;background:#dcfce7;color:#14532d;border-radius:99px;padding:3px 10px;font-size:.8rem;font-weight:600;margin:0 6px 6px 0}
.ans{background:#fff;border-left:5px solid #16a34a;padding:12px 14px;border-radius:8px;margin:.8rem 0;font-weight:500}
.card{background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:14px;margin:12px 0}
.sp{background:#fffbeb;border:2px dashed #f59e0b}.sp h3{margin:.2rem 0}
.btn{display:block;text-align:center;background:#16a34a;color:#fff!important;font-weight:700;padding:13px;border-radius:10px;text-decoration:none;border:0;width:100%;font-size:1rem;cursor:pointer}
.btn.alt{background:#fff;color:#16a34a!important;border:2px solid #16a34a}
.price{font-size:1.5rem;font-weight:800;color:#16a34a}.price s{color:#9ca3af;font-size:1rem;font-weight:500;margin-right:8px}
.opt{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:8px 0}.opt button{padding:11px;border:2px solid #d1d5db;background:#fff;border-radius:10px;font-weight:600;cursor:pointer}
.opt button.on{border-color:#16a34a;background:#dcfce7}.hid{display:none}
table{width:100%;border-collapse:collapse;background:#fff;font-size:.92rem}th,td{border:1px solid #e5e7eb;padding:8px;text-align:left}th{background:#f0fdf4}
ul.ck{list-style:none;padding:0}ul.ck li{padding:6px 0 6px 26px;position:relative}ul.ck li:before{content:"\\2714";position:absolute;left:0;color:#16a34a}
.vip{background:#f3f4f6;border:2px dashed #9ca3af;border-radius:12px;padding:14px;text-align:center}.vip.open{background:#dcfce7;border-color:#16a34a}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;padding:0;list-style:none}
.grid a{display:block;background:#fff;border:1px solid #e5e7eb;border-radius:8px;padding:9px;text-decoration:none;font-size:.9rem}
.mesh a{display:block;padding:4px 0}footer{background:#14532d;color:#d1fae5;padding:18px 0;margin-top:26px;font-size:.85rem}footer a{color:#bbf7d0}
.bar{position:fixed;left:0;right:0;bottom:0;display:flex;gap:8px;padding:8px;background:#fff;border-top:1px solid #e5e7eb;z-index:9}
.bar a{flex:1;text-align:center;padding:12px;border-radius:10px;font-weight:700;text-decoration:none;color:#fff}
.bar .c{background:#111827}.bar .wa{background:#16a34a}
@media(min-width:720px){h1{font-size:2rem}}
""".strip()

JS = r"""
(function(){
  var b=document.body, d=b.dataset||{};
  var S={slug:d.slug||"",locality:d.locality||"",service:d.service||"",pincode:d.pincode||"",
         landmark:d.landmark||"",wa:d.defaultWa||"__EMPIRE_WA__"};
  window.EMPIRE_ACTIVE_WA=S.wa;
  window.EMPIRE_ACTIVE_PHONE=S.wa;
  window.EMPIRE_COUPON="__COUPON__";
  var tier="",slot="";

  window.updateLead=function(){
    var msg="\uD83D\uDD25 NEW PRIORITY SECURITY ENQUIRY \u2014 "+(S.service||"Security")+" in "+(S.locality||"Bhubaneswar")+
      (S.pincode?" (PIN "+S.pincode+")":"")+" \u2014 Requirement: "+(tier||"Not selected")+" \u2014 Timeline: "+(slot||"Not selected")+
      " \u2014 Coupon: "+window.EMPIRE_COUPON+" \u2014 Please share rate card + deployment plan.";
    var url="https://wa.me/"+window.EMPIRE_ACTIVE_WA+"?text="+encodeURIComponent(msg);
    var n=document.querySelectorAll("[data-wa-link]");
    for(var i=0;i<n.length;i++){n[i].setAttribute("href",url);}
    var p=document.querySelectorAll("[data-call-link]");
    for(var j=0;j<p.length;j++){p[j].setAttribute("href","tel:+"+window.EMPIRE_ACTIVE_PHONE);}
    return url;
  };

  function pick(group,attr,cb){
    var bs=document.querySelectorAll(group+" button");
    for(var i=0;i<bs.length;i++){(function(x){x.addEventListener("click",function(){
      for(var k=0;k<bs.length;k++){bs[k].classList.remove("on");}
      x.classList.add("on");cb(x.getAttribute(attr));});})(bs[i]);}
  }
  pick("#tier","data-v",function(v){tier=v;var s2=document.getElementById("step2");if(s2){s2.classList.remove("hid");}window.updateLead();});
  pick("#slot","data-v",function(v){slot=v;var g=document.getElementById("go");if(g){g.classList.remove("hid");}window.updateLead();});

  /* Hinglish reward-locked share loop */
  var sh=document.getElementById("vip-share"),box=document.getElementById("vip-box");
  if(sh&&box){
    sh.addEventListener("click",function(){
      var t="Bhubaneswar security & fire-safety ka sahi rate guide: "+location.href+" \u2014 agency markup se bachein!";
      window.open("https://wa.me/?text="+encodeURIComponent(t),"_blank");
      sh.textContent="\u23F3 Unlocking...";
      setTimeout(function(){
        box.classList.add("open");
        box.querySelector(".code").textContent=window.EMPIRE_COUPON;
        box.querySelector(".lk").textContent="\uD83D\uDD13 VIP \u0915\u0942\u092A\u0928 \u0905\u0928\u0932\u0949\u0915! \u20B9500 off first month + Free Site Audit";
        sh.style.display="none";window.updateLead();
      },2500);
    });
  }
  window.updateLead();
})();
""".replace("__EMPIRE_WA__", EMPIRE_WA).replace("__COUPON__", COUPON)


# ----------------------------------------------------------------- HELPERS
def write(path, content):
    full = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def parse_price(pr):
    nums = [int(n.replace(",", "")) for n in re.findall(r"\d[\d,]*", pr or "")]
    if not nums:
        return None
    lo, hi = min(nums), max(nums)
    return lo, hi


def markup(lo, hi):
    f = lambda v: int(round(v * 1.25 / 10.0) * 10)
    return f(lo), f(hi)


def head(title, desc, canon, graph, og_title=None, og_desc=None):
    return ("<!DOCTYPE html>\n<html lang=\"en-IN\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<title>%s</title><meta name=\"description\" content=\"%s\">"
            "<meta name=\"robots\" content=\"index, follow, max-image-preview:large\">"
            "<link rel=\"canonical\" href=\"%s\">"
            "<meta property=\"og:type\" content=\"website\"><meta property=\"og:site_name\" content=\"%s\">"
            "<meta property=\"og:title\" content=\"%s\"><meta property=\"og:description\" content=\"%s\">"
            "<meta property=\"og:url\" content=\"%s\"><meta name=\"twitter:card\" content=\"summary\">"
            "<meta name=\"theme-color\" content=\"#16a34a\">"
            "<style>%s</style>"
            "<script type=\"application/ld+json\" id=\"ld-main\">%s</script></head>\n"
            % (esc(title), esc(desc), canon, esc(SHORT_NAME), esc(og_title or title),
               esc(og_desc or desc), canon, CSS, jdump({"@context": "https://schema.org", "@graph": graph})))


def footer_html():
    links = " &middot; ".join('<a href="https://%s.netlify.app/" rel="noopener">%s</a>' % (s, s) for s in SISTERS)
    return ("<footer><div class=\"w\"><p><strong>%s</strong> &mdash; independent directory. Always confirm the "
            "agency's PSARA licence number, guard verification and final monthly rate before signing any contract.</p>"
            "<p>Our Bhubaneswar network: %s</p><p><a href=\"/\">Home</a> &middot; "
            "Last build: %s</p></div></footer>" % (esc(SHORT_NAME), links, TODAY_HUMAN))


def action_bar(phone):
    return ("<div class=\"bar\"><a class=\"c\" data-call-link href=\"tel:+%s\">&#128222; Call</a>"
            "<a class=\"wa\" data-wa-link href=\"https://wa.me/%s\">&#128172; WhatsApp</a></div>" % (phone, phone))


def tail():
    return "<script src=\"/app.js\" defer></script></body></html>\n"


def breadcrumb(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(items)]}


def top_header():
    return ("<header class=\"top\"><div class=\"w\"><a href=\"/\">&#127858; %s</a></div></header>" % esc(SHORT_NAME))


def sponsor_default(locality):
    loc = esc(locality)
    return ("<div id=\"empire-sponsor-slot\"><div class=\"card sp\">"
            "<h3>&#128737; Security Agency in %s? List here</h3>"
            "<p>Does your agency serve %s? This top spot on the page is open for a licensed local security or fire-safety provider. "
            "Visitors here are already comparing monthly rates and ready to enquire.</p>"
            "<ul class=\"ck\"><li>Your name, number &amp; WhatsApp shown at the top of this %s page</li>"
            "<li>Enquiries go directly to you &mdash; no commission on your contracts</li>"
            "<li>Hindi/English: <em>Aapke area ke businesses ko seedha lead.</em></li></ul>"
            "<a class=\"btn\" target=\"_blank\" rel=\"noopener\" "
            "href=\"https://wa.me/%s?text=%s\">&#128172; WhatsApp to claim the %s slot</a></div></div>"
            % (loc, loc, loc, EMPIRE_WA,
               urllib.request.quote("I want to list my security agency on the %s page" % locality), loc))


# ----------------------------------------------------------------- LOAD DATA
def load_rows():
    rows = []
    seen = set()
    with open("data.csv", mode="r", encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f)
        for r in rd:
            r = {k: (v or "").strip() for k, v in r.items() if k is not None}
            slug = slugify(r.get("slug", "")) or slugify("%s-%s-%s" % (r.get("service"), r.get("locality"), r.get("pincode")))
            if not slug or slug in seen:
                continue
            seen.add(slug)
            r["slug"] = slug
            r["lslug"] = slugify(r.get("locality", ""))
            rows.append(r)
    return rows


# ----------------------------------------------------------------- PAGES
def landing_page(r, by_loc, by_service):
    slug, service, loc = r["slug"], r["service"], r["locality"]
    city = r.get("city") or "Bhubaneswar"
    pin, lm = r.get("pincode", ""), r.get("landmark", "")
    pr, ta = r.get("price_range", ""), r.get("turnaround", "")
    canon = "%s/%s/" % (DOMAIN, slug)
    wa = digits(r.get("whatsapp")) or EMPIRE_WA
    ph = digits(r.get("phone")) or wa
    rng = random.Random(slug)

    # 6-link mesh: 3 same-locality other services + 3 nearby localities same service
    same_loc = [x for x in by_loc.get(loc, []) if x["slug"] != slug]
    other_srv = [x for x in same_loc if x["service"] != service] or same_loc
    a = rng.sample(other_srv, min(3, len(other_srv))) if other_srv else []
    cand = {}
    for x in by_service.get(service, []):
        if x["locality"] != loc and x["locality"] not in cand:
            cand[x["locality"]] = x
    keys = sorted(cand)
    b = [cand[k] for k in rng.sample(keys, min(3, len(keys)))] if keys else []
    mesh = "".join("<a href=\"/%s/\">%s in %s</a>" % (x["slug"], esc(x["service"]), esc(x["locality"])) for x in a)
    mesh += "".join("<a href=\"/%s/\">%s in %s (nearby)</a>" % (x["slug"], esc(x["service"]), esc(x["locality"])) for x in b)

    title = "%s in %s, %s (PIN %s) – Rates %s" % (service, loc, city, pin, MONTH_YEAR)
    desc = ("%s in %s near %s: indicative rate %s, deployment turnaround %s. "
            "Compare licensed agencies vs commission agents and enquire on WhatsApp." % (service, loc, lm, pr, ta))
    ans = ("%s in %s (PIN %s) near %s: indicative monthly rates %s. Deployment turnaround: %s. "
           "Always ask for the agency's PSARA licence number before signing." % (service, loc, pin, lm, pr, ta))

    p = parse_price(pr)
    if p:
        mlo, mhi = markup(*p)
        anchor = ("<div class=\"price\"><s>~&#8377;%d&ndash;%d est. via agent</s> %s</div>"
                  "<small>Agent commission estimate is illustrative; direct-agency quotes vary by site and shift.</small>"
                  % (mlo, mhi, esc(pr)))
    else:
        anchor = "<div class=\"price\">%s</div>" % esc(pr)

    graph = [
        breadcrumb([("Home", DOMAIN + "/"), (loc, "%s/area/%s/" % (DOMAIN, r["lslug"])), (service, canon)]),
        {"@type": ["LocalBusiness", "ProfessionalService"], "@id": canon + "#service",
         "name": "%s in %s" % (service, loc), "url": canon, "telephone": "+" + ph,
         "priceRange": pr, "serviceType": service,
         "address": {"@type": "PostalAddress", "addressLocality": loc, "addressRegion": "Odisha",
                     "postalCode": pin, "addressCountry": "IN"},
         "areaServed": [{"@type": "Place", "name": loc,
                         "address": {"@type": "PostalAddress", "postalCode": pin,
                                     "addressLocality": city, "addressRegion": "Odisha", "addressCountry": "IN"}},
                        {"@type": "City", "name": "Bhubaneswar"}],
         "geo": {"@type": "GeoCoordinates", "latitude": 20.2961, "longitude": 85.8245}},
        {"@type": "FAQPage", "@id": canon + "#faq", "url": canon, "dateModified": TODAY_ISO,
         "mainEntity": [{"@type": "Question", "name": r.get("faq_q", ""),
                         "acceptedAnswer": {"@type": "Answer", "text": r.get("faq_a", "")}}]},
        {"@type": "WebPage", "@id": canon, "url": canon, "name": title, "dateModified": TODAY_ISO,
         "inLanguage": "en-IN"},
    ]

    body = (
        "<body data-slug=\"%s\" data-locality=\"%s\" data-service=\"%s\" data-pincode=\"%s\" "
        "data-landmark=\"%s\" data-default-wa=\"%s\">" % (esc(slug), esc(loc), esc(service), esc(pin), esc(lm), wa)
        + top_header() + "<main class=\"w\">"
        "<nav aria-label=\"Breadcrumb\"><small><a href=\"/\">Home</a> &rsaquo; <a href=\"/area/%s/\">%s</a> &rsaquo; %s</small></nav>"
        "<h1>%s in %s, %s</h1>"
        "<span class=\"badge\">Page built: %s</span><span class=\"badge\">Rates guide for %s</span>"
        "<div class=\"ans\">%s</div>"
        % (r["lslug"], esc(loc), esc(service), esc(service), esc(loc), esc(city), TODAY_HUMAN, MONTH_YEAR, esc(ans))
        + sponsor_default(loc)
        + "<div class=\"card\"><h2 style=\"margin-top:0\">Indicative monthly rate</h2>" + anchor +
        "<p>Near <strong>%s</strong>, PIN <strong>%s</strong>. Deployment turnaround: <strong>%s</strong>.</p></div>"
        % (esc(lm), esc(pin), esc(ta))
        + "<div class=\"card\"><h2 style=\"margin-top:0\">Get a quote in 2 taps</h2>"
        "<p><strong>Step 1:</strong> What do you need?</p><div class=\"opt\" id=\"tier\">"
        "<button data-v=\"1-3 Guards\">1&ndash;3 Guards</button><button data-v=\"3-10 Guards\">3&ndash;10 Guards</button>"
        "<button data-v=\"10-25 Guards\">10&ndash;25 Guards</button><button data-v=\"25+ Guards\">25+ Guards</button></div>"
        "<div id=\"step2\" class=\"hid\"><p><strong>Step 2:</strong> When should deployment start?</p><div class=\"opt\" id=\"slot\">"
        "<button data-v=\"Today\">Today</button><button data-v=\"This Week\">This Week</button>"
        "<button data-v=\"This Month\">This Month</button></div></div>"
        "<a id=\"go\" class=\"btn hid\" data-wa-link target=\"_blank\" rel=\"noopener\" href=\"https://wa.me/%s\">"
        "&#128293; Send Priority Enquiry on WhatsApp</a></div>" % wa
        + "<h2>Direct PSARA-licensed agency vs commission agent</h2>"
        "<div style=\"overflow-x:auto\"><table><tr><th></th><th>Direct agency</th><th>Commission agent</th></tr>"
        "<tr><td>Price</td><td>Agency's own monthly rate</td><td>Rate + agent margin</td></tr>"
        "<tr><td>Guard verification</td><td>Police verification on file</td><td>Often unverified</td></tr>"
        "<tr><td>Accountability</td><td>Licence &amp; supervisor visible</td><td>Agency may change</td></tr>"
        "<tr><td>Replacements</td><td>Handled by direct supervisor</td><td>Relayed second-hand</td></tr></table></div>"
        "<h2>3-point checklist before you book</h2><ul class=\"ck\">"
        "<li>PSARA licence: ask for the licence number and confirm it with the licensing authority.</li>"
        "<li>Police-verified guards: ask for verification records and ID for every guard deployed.</li>"
        "<li>Fire-NOC &amp; rate transparency: ask for fire-safety compliance papers and a written rate card (wages, PF/ESI, GST).</li></ul>"
        "<div class=\"vip\" id=\"vip-box\"><div class=\"lk\">&#128274; VIP &#2325;&#2370;&#2346;&#2344; &#2325;&#2379;&#2337;</div>"
        "<p>Apne office WhatsApp group mein ye Bhubaneswar security &amp; fire-safety rate guide share karein &mdash; "
        "business owners ko agency markup se bachayein aur <strong>&#8377;500 off first month + Free Site Security Audit</strong> unlock karein.</p>"
        "<div class=\"code\" style=\"font-size:1.3rem;font-weight:800\">&bull;&bull;&bull;&bull;&bull;&bull;&bull;&bull;&bull;&bull;&bull;</div>"
        "<button class=\"btn\" id=\"vip-share\" type=\"button\">&#128228; Share on WhatsApp &amp; Unlock</button></div>"
        "<h2>FAQ</h2><div class=\"card\"><strong>%s</strong><p>%s</p></div>"
        "<h2>Related security &amp; safety services</h2><div class=\"mesh card\">%s</div>"
        "<p><a href=\"/area/%s/\">All security services in %s</a> &middot; <a href=\"/pincode/%s/\">All services in PIN %s</a></p>"
        "</main>" % (esc(r.get("faq_q", "")), esc(r.get("faq_a", "")), mesh, r["lslug"], esc(loc), esc(pin), esc(pin))
        + footer_html() + action_bar(wa) + tail()
    )
    return head(title, desc, canon, graph) + body


def hub_page(kind, name, key, rows, canon):
    if kind == "area":
        title = "Security & Safety Services in %s, Bhubaneswar – %d Listings (%s)" % (name, len(rows), MONTH_YEAR)
        h1 = "Security &amp; Safety Services in %s" % esc(name)
        desc = "Browse %d security, fire-safety and facility pages for %s, Bhubaneswar with indicative monthly rates." % (len(rows), name)
        crumb_name = name
    else:
        title = "Security & Safety Services in PIN %s, Bhubaneswar – %d Listings (%s)" % (name, len(rows), MONTH_YEAR)
        h1 = "Security &amp; Safety Services in PIN %s" % esc(name)
        desc = "Browse %d security and safety pages covering PIN %s in Bhubaneswar & Khordha." % (len(rows), name)
        crumb_name = "PIN " + name
    graph = [breadcrumb([("Home", DOMAIN + "/"), (crumb_name, canon)]),
             {"@type": "CollectionPage", "@id": canon, "url": canon, "name": title, "dateModified": TODAY_ISO,
              "inLanguage": "en-IN"}]
    first = rows[0]
    items = "".join("<li><a href=\"/%s/\">%s%s</a></li>" % (
        x["slug"], esc(x["service"]), (" &ndash; " + esc(x["locality"])) if kind == "pincode" else "") for x in rows)
    body = ("<body data-slug=\"%s-%s\" data-locality=\"%s\" data-service=\"Security\" data-pincode=\"%s\" "
            "data-landmark=\"\" data-default-wa=\"%s\">" % (kind, esc(key), esc(first["locality"] if kind == "area" else "Bhubaneswar"),
                                                           esc(first["pincode"] if kind == "pincode" else first.get("pincode", "")), EMPIRE_WA)
            + top_header() + "<main class=\"w\"><h1>%s</h1><span class=\"badge\">Page built: %s</span>"
            "<span class=\"badge\">Rates guide for %s</span>"
            "<div class=\"ans\">%d security, fire-safety and facility pages for %s. Compare indicative monthly rates and ask for the PSARA licence number before signing.</div>"
            % (h1, TODAY_HUMAN, MONTH_YEAR, len(rows), esc(crumb_name))
            + sponsor_default(first["locality"] if kind == "area" else "Bhubaneswar")
            + "<h2>All listings</h2><ul class=\"grid\">%s</ul></main>" % items
            + footer_html() + action_bar(EMPIRE_WA) + tail())
    return head(title, desc, canon, graph) + body


def home_page(top_locs, top_pins, total):
    canon = DOMAIN + "/"
    title = SITE_NAME
    desc = ("Compare security guards, event bouncers, fire safety, biometric access, CCTV and facility management across "
            "Bhubaneswar & Khordha, Odisha. %d pages with indicative monthly rates." % total)
    graph = [
        {"@type": "WebSite", "@id": canon + "#website", "url": canon, "name": SHORT_NAME, "inLanguage": "en-IN"},
        {"@type": "WebPage", "@id": canon, "url": canon, "name": title, "dateModified": TODAY_ISO},
        breadcrumb([("Home", canon)]),
    ]
    loc_grid = "".join("<li><a href=\"/area/%s/\">%s</a></li>" % (slugify(l), esc(l)) for l in top_locs)
    pin_grid = "".join("<li><a href=\"/pincode/%s/\">PIN %s</a></li>" % (esc(p), esc(p)) for p in top_pins)
    body = ("<body data-slug=\"home\" data-locality=\"Bhubaneswar\" data-service=\"Security\" data-pincode=\"\" "
            "data-landmark=\"\" data-default-wa=\"%s\">" % EMPIRE_WA
            + top_header() + "<main class=\"w\"><h1>Security, Fire Safety &amp; Facility Services in Bhubaneswar</h1>"
            "<span class=\"badge\">Page built: %s</span><span class=\"badge\">Rates guide for %s</span>"
            "<div class=\"ans\">Find trained guards, event bouncers, fire extinguishers, biometric access, CCTV and housekeeping staff in "
            "Bhubaneswar &amp; Khordha. Pick your locality, compare indicative monthly rates and enquire on WhatsApp.</div>"
            % (TODAY_HUMAN, MONTH_YEAR)
            + sponsor_default("Bhubaneswar")
            + "<h2>Browse by locality</h2><ul class=\"grid\">%s</ul><h2>Browse by pincode</h2><ul class=\"grid\">%s</ul>"
            "</main>" % (loc_grid, pin_grid)
            + footer_html() + action_bar(EMPIRE_WA) + tail())
    return head(title, desc, canon, graph) + body


# ----------------------------------------------------------------- SITEMAPS / NETLIFY
def build_sitemaps(urls):
    chunks = [urls[i:i + CHUNK] for i in range(0, len(urls), CHUNK)] or [[]]
    names = []
    for i, ch in enumerate(chunks, 1):
        body = "".join("<url><loc>%s</loc><lastmod>%s</lastmod></url>" % (u, TODAY_ISO) for u in ch)
        write("sitemap-%d.xml" % i,
              "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\">%s</urlset>\n" % body)
        names.append("sitemap-%d.xml" % i)
    idx = "".join("<sitemap><loc>%s/%s</loc><lastmod>%s</lastmod></sitemap>" % (DOMAIN, n, TODAY_ISO) for n in names)
    write("sitemap-index.xml",
          "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<sitemapindex xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\">%s</sitemapindex>\n" % idx)


def indexnow_ping(urls):
    payload = json.dumps({"host": "bbsr-security.netlify.app", "key": INDEXNOW_KEY,
                          "keyLocation": "%s/%s.txt" % (DOMAIN, INDEXNOW_KEY),
                          "urlList": urls[:10000]}).encode("utf-8")

    def _go():
        try:
            req = urllib.request.Request("https://api.indexnow.org/indexnow", data=payload, method="POST",
                                         headers={"Content-Type": "application/json; charset=utf-8"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                print("IndexNow ping status:", resp.status)
        except Exception as e:  # never break the build
            print("IndexNow ping skipped:", e)

    t = threading.Thread(target=_go, daemon=True)
    t.start()
    return t


# ----------------------------------------------------------------- MAIN
def main():
    rows = load_rows()
    if not rows:
        raise SystemExit("data.csv has no usable rows")
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)

    by_loc, by_service, by_pin = {}, {}, {}
    for r in rows:
        by_loc.setdefault(r["locality"], []).append(r)
        by_service.setdefault(r["service"], []).append(r)
        by_pin.setdefault(r["pincode"], []).append(r)

    urls = [DOMAIN + "/"]
    for r in rows:
        write("%s/index.html" % r["slug"], landing_page(r, by_loc, by_service))
        urls.append("%s/%s/" % (DOMAIN, r["slug"]))

    top_locs = [l for l, _ in sorted(by_loc.items(), key=lambda kv: (-len(kv[1]), kv[0]))][:N_LOCALITY_HUBS]
    top_pins = [p for p, _ in sorted(by_pin.items(), key=lambda kv: (-len(kv[1]), kv[0])) if p][:N_PINCODE_HUBS]

    for l in top_locs:
        s = slugify(l)
        c = "%s/area/%s/" % (DOMAIN, s)
        write("area/%s/index.html" % s, hub_page("area", l, s, by_loc[l], c))
        urls.append(c)
    for p in top_pins:
        c = "%s/pincode/%s/" % (DOMAIN, p)
        write("pincode/%s/index.html" % p, hub_page("pincode", p, p, by_pin[p], c))
        urls.append(c)

    write("index.html", home_page(top_locs, top_pins, len(rows)))
    write("app.js", JS)
    build_sitemaps(urls)
    write("robots.txt", "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap-index.xml\n" % DOMAIN)
    write("_headers",
          "/*\n  X-Robots-Tag: index, follow\n  X-Content-Type-Options: nosniff\n  Cache-Control: public, max-age=0, must-revalidate\n\n"
          "/app.js\n  Cache-Control: public, max-age=86400\n\n"
          "/sitemap-*.xml\n  Cache-Control: public, max-age=3600\n")
    write("%s.txt" % INDEXNOW_KEY, INDEXNOW_KEY)

    t = indexnow_ping(urls)
    t.join(timeout=20)
    print("Built %d landing pages, %d locality hubs, %d pincode hubs, %d sitemap URLs (%s)." %
          (len(rows), len(top_locs), len(top_pins), len(urls), TODAY_ISO))


if __name__ == "__main__":
    main()
