#!/usr/bin/env python3
"""
Webby Instant Custom Demo Generator (N3)
Turns a single JSON prospect config into a standalone, zero-dependency,
mobile-first interactive WhatsApp booking preview HTML in <1 second.

Usage:
  python customize_demo.py --config sample-client-config.json --out out/dr-nishan-demo.html
"""
import argparse, json, pathlib, html, re, sys

TEMPLATE_PATH = pathlib.Path(__file__).with_name("index.html")


def esc_js_str(val: str) -> str:
    return json.dumps(str(val), ensure_ascii=False)


def main():
    ap = argparse.ArgumentParser(description="Generate a branded Webby booking demo HTML from JSON.")
    ap.add_argument("--config", required=True, help="Path to prospect JSON config.")
    ap.add_argument("--out", required=True, help="Output standalone HTML path.")
    args = ap.parse_args()

    cfg = json.loads(pathlib.Path(args.config).read_text(encoding="utf-8"))
    template = TEMPLATE_PATH.read_text(encoding="utf-8")

    niche_key = cfg.get("niche", "salon")
    if niche_key not in {"salon", "dental", "gym", "restaurant", "hotel"}:
        niche_key = "salon"

    business = cfg["business_name"]
    city = cfg.get("city", "New Delhi")
    whatsapp = re.sub(r"\D+", "", str(cfg.get("whatsapp_number", "")))
    accent = cfg.get("accent_hex", "#22d3ee")
    accent2 = cfg.get("accent2_hex", "#a855f7")
    cta_text_hex = cfg.get("cta_text_hex", "#04121a")
    currency = cfg.get("currency_symbol", "₹")

    services = cfg.get("services") or []
    slots = cfg.get("slots") or []
    stats = cfg.get("stats") or [["24/7", "Booking open"], ["<30s", "To confirm slot"], ["0%", "App commission"]]
    features = cfg.get("features") or [
        ["Transparent Pricing", "Clear upfront rates stop endless 'price pls' DMs."],
        ["Instant Slot Picker", "Customers pick real open hours on mobile in seconds."],
        ["1-Tap WhatsApp Confirm", "Clean booking summary goes straight to your front desk."],
    ]

    override_obj = {
        "name": business,
        "eyebrow": cfg.get("eyebrow", f"Custom Sample Preview for {business} · {city} · Built by Webby"),
        "headline": cfg.get("headline", f"24/7 mobile booking for {business}, straight to WhatsApp."),
        "subhead": cfg.get("subhead", f"Customers in {city} see your services, pick a time slot, and confirm directly on WhatsApp in under 30 seconds."),
        "stats": stats,
        "widgetTitle": cfg.get("widget_title", f"Book with {business}"),
        "services": services,
        "slots": slots,
        "features": features,
    }

    # Replace theme colors + title
    out_html = template
    out_html = re.sub(r"--accent:\s*#[0-9a-fA-F]{3,8};", f"--accent: {accent};", out_html)
    out_html = re.sub(r"--accent-2:\s*#[0-9a-fA-F]{3,8};", f"--accent-2: {accent2};", out_html)
    out_html = re.sub(r"--cta-text:\s*#[0-9a-fA-F]{3,8};", f"--cta-text: {cta_text_hex};", out_html)
    out_html = out_html.replace(
        "<title>Webby — Live Business Booking Demo (Switchable Niche Preview)</title>",
        f"<title>{html.escape(business)} — Live Booking Preview by Webby</title>",
    )

    # Inject single-brand override cleanly right before render();
    wa_block = ""
    if whatsapp:
        wa_block = f"""
      const waUrl = `https://wa.me/{whatsapp}?text=${{encodeURIComponent(msg)}}`;
      toast.innerHTML = `<strong>Booking Ready!</strong> <a href="${{waUrl}}" target="_blank" rel="noopener" style="color:var(--ok);font-weight:700;text-decoration:underline;">Send directly on WhatsApp →</a><br/><em>"${{msg}}"</em>`;
      window.open(waUrl, "_blank", "noopener");
"""
    else:
        wa_block = """
      toast.innerHTML = `<strong>Sample Preview Ready!</strong> On your live site this opens WhatsApp directly with:<br/><em>"${msg}"</em>`;
"""

    inject = f"""
    // --- CUSTOM PROSPECT OVERRIDE ({business}) ---
    current = {esc_js_str(niche_key)};
    const __CUSTOM__ = {json.dumps(override_obj, ensure_ascii=False)};
    if (__CUSTOM__.services && __CUSTOM__.services.length) NICHES[current].services = __CUSTOM__.services;
    if (__CUSTOM__.slots && __CUSTOM__.slots.length) NICHES[current].slots = __CUSTOM__.slots;
    Object.assign(NICHES[current], {{
      name: __CUSTOM__.name,
      eyebrow: __CUSTOM__.eyebrow,
      headline: __CUSTOM__.headline,
      subhead: __CUSTOM__.subhead,
      stats: __CUSTOM__.stats,
      widgetTitle: __CUSTOM__.widgetTitle,
      features: __CUSTOM__.features
    }});
    document.querySelector(".switcher").style.display = "none";
    document.getElementById("bookBtn").onclick = () => {{
      const d = NICHES[current];
      const name = document.getElementById("custName").value.trim() || "Guest";
      const date = document.getElementById("bookDate").value || tomorrow;
      const items = [...selectedServices].map(i => d.services[i]);
      const sum = items.reduce((a, b) => a + b.price, 0);
      const list = items.map(i => `${{i.name}} (${{i.price === 0 ? "Free" : {esc_js_str(currency)} + i.price.toLocaleString("en-IN")}})`).join(", ");
      const msg = `Hi ${{d.name}}! Booking request from ${{name}}: ${{list}} on ${{date}} at ${{selectedSlot}}. Est. Total: ${{sum === 0 ? "Free" : {esc_js_str(currency)} + sum.toLocaleString("en-IN")}}.`;
      const toast = document.getElementById("toast");
      {wa_block}
      toast.classList.add("show");
    }};
    // Swap currency symbol if custom
    if ({esc_js_str(currency)} !== "₹") {{
      const origFmt = formatINR;
      window.formatINR = (n) => n === 0 ? "Free" : {esc_js_str(currency)} + n.toLocaleString("en-US");
    }}
"""
    if "render();" not in out_html:
        sys.exit("Template missing render(); anchor")
    out_html = out_html.replace("    render();\n  </script>", inject + "\n    render();\n  </script>", 1)

    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(out_html, encoding="utf-8")
    print(f"OK generated {out_path} ({out_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
