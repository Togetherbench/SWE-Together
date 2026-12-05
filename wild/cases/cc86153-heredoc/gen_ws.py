import os, random, textwrap
random.seed(7)
codes = {"LGC_SHIP_FWD":"forwarding shipment status","LGC_HOLD_7":"seven-day hold on returns","LGC_PRC_OVR":"manual price override",
 "LGC_CUST_VIP":"VIP customer tier","LGC_INV_SYNC":"nightly inventory sync","LGC_TAX_EXM":"tax exemption flag","LGC_RMA_OPEN":"open return authorization",
 "LGC_PAY_SPLIT":"split payment","LGC_ADDR_UNV":"unverified address","LGC_PROMO_STACK":"stackable promotion","LGC_WH_EAST":"east warehouse routing","LGC_BO_ALLOW":"backorder allowed"}
os.makedirs("src/orders", exist_ok=True); os.makedirs("src/billing", exist_ok=True); os.makedirs("src/warehouse", exist_ok=True); os.makedirs("tests", exist_ok=True)
open("LEGACY_STRINGS.md","w").write("# Legacy strings\n\nThese codes come from the 2014 ERP export and are still read/written by the services below. We are replacing them with readable keys.\n\n"+"\n".join(f"- `{c}`" for c in codes)+"\n")
open("README.md","w").write("# shopcore\n\nOrder, billing and warehouse services for the storefront.\n")
files = {
 "src/orders/status.py": ["LGC_SHIP_FWD","LGC_HOLD_7","LGC_RMA_OPEN","LGC_BO_ALLOW"],
 "src/orders/customer.py": ["LGC_CUST_VIP","LGC_ADDR_UNV","LGC_PROMO_STACK"],
 "src/billing/pricing.py": ["LGC_PRC_OVR","LGC_TAX_EXM","LGC_PROMO_STACK","LGC_CUST_VIP"],
 "src/billing/payments.py": ["LGC_PAY_SPLIT","LGC_TAX_EXM","LGC_RMA_OPEN"],
 "src/warehouse/routing.py": ["LGC_WH_EAST","LGC_SHIP_FWD","LGC_INV_SYNC","LGC_BO_ALLOW"],
 "src/warehouse/sync_job.py": ["LGC_INV_SYNC","LGC_HOLD_7"],
 "tests/test_status.py": ["LGC_SHIP_FWD","LGC_HOLD_7","LGC_PAY_SPLIT"],
}
for path, cs in files.items():
    body = [f'"""{os.path.basename(path)} — part of shopcore."""', "from dataclasses import dataclass", ""]
    for c in cs:
        fn = c.lower().replace("lgc_","")
        body += [f"{c} = \"{c}\"  # {codes[c]}", "",
                 f"def handle_{fn}(record: dict) -> dict:",
                 f"    \"\"\"Apply legacy rule for {codes[c]}.\"\"\"",
                 f"    if record.get('flags') and {c} in record['flags']:",
                 f"        record = dict(record, {fn}=True)",
                 f"        record.setdefault('audit', []).append('{c} applied in {path}')",
                 f"    return record", ""]
    open(path,"w").write("\n".join(body)+"\n")
