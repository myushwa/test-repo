#!/usr/bin/env python3
import json
import requests
from html import escape
from xml.etree import ElementTree as ET

COMPAT_LEVEL = "1149"
TRADING_ENDPOINT = "https://api.ebay.com/ws/api.dll"

def load_access_token(token_json_path="ebay_tokens.json") -> str:
    with open(token_json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    token = data.get("access_token") or data.get("accessToken") or data.get("access-token")
    if not token:
        raise ValueError("access_token が見つかりません")
    return token

def build_picture_details(urls):
    lines = ["<PictureDetails>"]
    for u in urls[:5]:
        lines.append(f"  <ExternalPictureURL>{escape(u)}</ExternalPictureURL>")
    lines.append("</PictureDetails>")
    return "\n".join(lines)

def build_addfixedprice_xml(item, urls, default_category=57720):
    title = escape(str(item.get("Title") or "NoTitle"))
    price = float(item.get("StartPrice") or 100.0)
    sku = escape(str(item.get("SKU") or "SKU_MISSING"))
    condition_id = int(item.get("ConditionID") or 3000)
    duration = escape(str(item.get("ListingDuration") or "GTC"))
    category_id = int(item.get("CategoryID") or default_category)
    qty = int(item.get("Quantity") or 1)
    picture_block = build_picture_details(urls)

    xml = f'''<?xml version="1.0" encoding="utf-8"?>
<AddFixedPriceItemRequest xmlns="urn:ebay:apis:eBLBaseComponents">
  <ErrorLanguage>en_US</ErrorLanguage>
  <WarningLevel>High</WarningLevel>
  <Version>{COMPAT_LEVEL}</Version>
  <Item>
    <SKU>{sku}</SKU>
    <Title>{title}</Title>
    <PrimaryCategory><CategoryID>{category_id}</CategoryID></PrimaryCategory>
    <ConditionID>{condition_id}</ConditionID>
    <StartPrice currencyID="USD">{price}</StartPrice>
    <ListingType>FixedPriceItem</ListingType>
    <ListingDuration>{duration}</ListingDuration>
    <Quantity>{qty}</Quantity>
    <Country>JP</Country>
    <Currency>USD</Currency>
    <Location>Tokyo</Location>
    {picture_block}
  </Item>
</AddFixedPriceItemRequest>'''
    return xml

def build_getitem_xml(item_id):
    xml = f'''<?xml version="1.0" encoding="utf-8"?>
<GetItemRequest xmlns="urn:ebay:apis:eBLBaseComponents">
  <ErrorLanguage>en_US</ErrorLanguage>
  <WarningLevel>High</WarningLevel>
  <Version>{COMPAT_LEVEL}</Version>
  <ItemID>{item_id}</ItemID>
  <DetailLevel>ReturnAll</DetailLevel>
</GetItemRequest>'''
    return xml

def call_trading_api(call_name, xml_body, access_token, site_id=0):
    headers = {
        "X-EBAY-API-CALL-NAME": call_name,
        "X-EBAY-API-SITEID": str(site_id),
        "X-EBAY-API-COMPATIBILITY-LEVEL": COMPAT_LEVEL,
        "X-EBAY-API-IAF-TOKEN": access_token,
        "Content-Type": "text/xml"
    }
    resp = requests.post(TRADING_ENDPOINT, data=xml_body.encode("utf-8"), headers=headers, timeout=90)
    text = resp.text
    parsed = {"Ack": None, "Errors": [], "ItemID": None}
    try:
        ns = {"e": "urn:ebay:apis:eBLBaseComponents"}
        root = ET.fromstring(text)
        parsed["Ack"] = root.findtext(".//e:Ack", namespaces=ns)
        parsed["ItemID"] = root.findtext(".//e:ItemID", namespaces=ns)
        for err in root.findall(".//e:Errors", namespaces=ns):
            parsed["Errors"].append({
                "code": err.findtext("e:ErrorCode", namespaces=ns),
                "severity": err.findtext("e:SeverityCode", namespaces=ns),
                "short": err.findtext("e:ShortMessage", namespaces=ns),
                "long": err.findtext("e:LongMessage", namespaces=ns),
            })
    except Exception as e:
        parsed["Errors"].append({"code":"PARSE","severity":"Error","short":"Parse error","long":str(e)})
    return resp.status_code, text, parsed

def parse_getitem_response(xml_text):
    ns = {"e": "urn:ebay:apis:eBLBaseComponents"}
    root = ET.fromstring(xml_text)
    picture_urls = []
    for url_elem in root.findall(".//e:PictureURL", namespaces=ns):
        if url_elem.text:
            picture_urls.append(url_elem.text)
    return picture_urls

if __name__ == "__main__":
    item = {
        "SKU": "TESTSKU001",
        "Title": "SEIKO Quartz Movement Z#TEST",
        "StartPrice": 199.99,
        "ConditionID": 3000,
        "ListingDuration": "GTC",
        "CategoryID": 57720,
        "Quantity": 1
    }
    urls = [
        "https://djc-kiku.biz/eBayImages/v1198942533/v1198942533_01.jpg",
        "https://djc-kiku.biz/eBayImages/v1198942533/v1198942533_02.jpg",
        "https://djc-kiku.biz/eBayImages/v1198942533/v1198942533_03.jpg",
        "https://djc-kiku.biz/eBayImages/v1198942533/v1198942533_04.jpg",
        "https://djc-kiku.biz/eBayImages/v1198942533/v1198942533_05.jpg",
    ]
    token = load_access_token("ebay_tokens.json")
    xml_body = build_addfixedprice_xml(item, urls)
    status, text, parsed = call_trading_api("AddFixedPriceItem", xml_body, token, site_id=0)
    print(status, parsed)
