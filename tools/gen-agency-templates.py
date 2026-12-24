#!/usr/bin/env python3
"""Generate Petakan Studio board templates for social-media-agency operations.

Writes server/assets/templates-agency/ then repacks server/assets/templates.boardarchive
using the same layout build-template-archive (Go) expects:
    version.json
    <boardId>/board.jsonl
Run: python3 tools/gen-agency-templates.py
"""
import json
import os
import random
import string
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "server", "assets", "templates-boardarchive")
OUT = os.path.join(ROOT, "server", "assets", "templates.boardarchive")

USERS = ["petakan-owner-000000000000"]
rnd = random.Random(20261217)


def nid():
    return "".join(rnd.choice(string.ascii_lowercase + string.digits) for _ in range(26))


COLORS = ["propColorGray", "propColorBlue", "propColorYellow", "propColorOrange",
          "propColorPurple", "propColorPink", "propColorRed", "propColorGreen", "propColorBrown"]


def prop(name, options, ptype="select"):
    """options: list of str for select, empty for other types."""
    return {
        "id": nid(),
        "name": name,
        "options": [{"color": COLORS[i % len(COLORS)], "id": nid(), "value": v}
                    for i, v in enumerate(options)],
        "type": ptype,
    }


def build_board(title, description, icon, props, cards, views):
    """cards: list of (title, icon, {propName: optionValue}, is_template)
    views: list of (title, viewType, groupByName, [propNames visible])"""
    bid = nid()
    now = 1797552000000
    board = {
        "id": bid, "teamId": "", "channelId": "",
        "createdBy": USERS[0], "modifiedBy": USERS[0],
        "type": "P", "minimumRole": "",
        "title": title, "description": description, "icon": icon,
        "showDescription": True, "isTemplate": False, "templateVersion": 0,
        "properties": {}, "cardProperties": props,
        "createAt": now, "updateAt": now, "deleteAt": 0,
    }
    lines = [{"type": "board", "data": board}]

    card_ids = []
    for ctitle, cicon, cprops, is_tpl in cards:
        cid = nid()
        card_ids.append(cid)
        values = {}
        for pname, oval in cprops.items():
            if oval in ("", None):
                continue
            p = next(p for p in props if p["name"] == pname)
            if not p["options"]:
                # date / number / text property: store the raw value
                values[p["id"]] = oval
                continue
            opt = next((o for o in p["options"] if o["value"] == oval), None)
            if opt is None:
                continue
            values[p["id"]] = [opt["id"]] if p["type"] == "multiSelect" else opt["id"]
        lines.append({"type": "block", "data": {
            "id": cid, "parentId": bid, "createdBy": USERS[0], "modifiedBy": USERS[0],
            "schema": 1, "type": "card", "title": ctitle,
            "fields": {"contentOrder": [], "icon": cicon, "isTemplate": is_tpl,
                       "properties": values},
            "createAt": now, "updateAt": now, "deleteAt": 0, "boardId": bid}})

    for vtitle, vtype, group_by, visible in views:
        group_id = ""
        visible_ids = []
        if group_by:
            group_id = next(p for p in props if p["name"] == group_by)["id"]
        for pname in visible:
            p = next(p for p in props if p["name"] == pname)
            visible_ids.append(p["id"])
        fields = {
            "cardOrder": card_ids if vtype == "board" else [],
            "collapsedOptionIds": [],
            "columnCalculations": {},
            "columnWidths": {"__title": 260},
            "defaultTemplateId": "",
            "filter": {"filters": [], "operation": "and"},
            "groupById": group_id,
            "hiddenOptionIds": [],
            "kanbanCalculations": {},
            "sortOptions": [],
            "viewType": vtype,
            "visibleOptionIds": [o["id"] for p in props if p["name"] == group_by
                                 for o in p["options"]] if group_by else [],
            # gallery + calendar only render titles when __title is in visiblePropertyIds
            "visiblePropertyIds": visible_ids + (["__title"] if vtype in ("gallery", "calendar") else []),
        }
        lines.append({"type": "block", "data": {
            "id": nid(), "parentId": bid, "createdBy": USERS[0], "modifiedBy": USERS[0],
            "schema": 1, "type": "view", "title": vtitle, "fields": fields,
            "createAt": now, "updateAt": now, "deleteAt": 0, "boardId": bid}})

    return bid, lines


BOARDS = []

# 1. Client Pipeline
p_status = prop("Deal Stage", ["Lead \U0001F331", "Discovery Call", "Proposal Sent",
                              "Negotiation", "Retainer Active \u2705", "On Hold", "Lost"])
p_service = prop("Service Line", ["Social Media Management", "Content Production",
                                  "Paid Ads / Performance", "KOL & Influencer",
                                  "Brand Strategy", "Community Management"])
p_owner = prop("Account Manager", [], "multiPerson")
p_primary = prop("Primary Contact", [], "text")
p_value = prop("Monthly Retainer (IDR)", [], "number")
p_platform = prop("Main Platforms", ["Instagram", "TikTok", "YouTube", "LinkedIn",
                                     "Facebook", "X / Twitter", "Multi-platform"], "multiSelect")
p_close = prop("Target Start", [], "date")
p_health = prop("Account Health", ["\U0001F7E2 Healthy", "\U0001F7E1 At Risk", "\U0001F534 Churn Risk"])
BOARDS.append(build_board(
    "Client Pipeline", "Track every prospect from first DM to signed retainer. "
    "One card = one brand.", "\U0001F91D",
    [p_status, p_service, p_owner, p_primary, p_value, p_platform, p_close, p_health],
    [("Contoh: Kopi Kenangan Senja", "\u2615",
      {"Deal Stage": "Discovery Call", "Service Line": "Social Media Management",
       "Monthly Retainer (IDR)": 15000000, "Main Platforms": "Instagram",
       "Target Start": 1796256000000, "Account Health": "\U0001F7E2 Healthy"}, False),
     ("Contoh: Skincare Lokal", "\U0001F9F4",
      {"Deal Stage": "Proposal Sent", "Service Line": "Content Production",
       "Monthly Retainer (IDR)": 8500000, "Main Platforms": "TikTok",
       "Target Start": 1797552000000, "Account Health": "\U0001F7E1 At Risk"}, False),
     ("Contoh: F&B Chain", "\U0001F35C",
      {"Deal Stage": "Retainer Active \u2705", "Service Line": "KOL & Influencer",
       "Monthly Retainer (IDR)": 32000000, "Main Platforms": "Multi-platform",
       "Target Start": 1794873600000, "Account Health": "\U0001F7E2 Healthy"}, False),
     ("Contoh: Fintech App", "\U0001F4B3",
      {"Deal Stage": "Lead \U0001F331", "Service Line": "Paid Ads / Performance",
       "Monthly Retainer (IDR)": 12000000, "Main Platforms": "TikTok",
       "Account Health": "\U0001F7E2 Healthy"}, False)],
    [("Pipeline (Board)", "board", "Deal Stage", ["Deal Stage", "Service Line", "Monthly Retainer (IDR)"]),
     ("By Service Line", "board", "Service Line", ["Deal Stage", "Monthly Retainer (IDR)"]),
     ("Semua Klien (Table)", "table", "", ["Deal Stage", "Service Line", "Account Manager",
                                           "Monthly Retainer (IDR)", "Target Start", "Account Health"]),
     ("Onboarding Calendar", "calendar", "", ["Deal Stage", "Account Health"])]))

# 2. Content Calendar
c_status = prop("Status", ["Ideation \U0001F4A1", "Script / Copywriting", "Shoot / Production",
                           "Editing", "Client Review", "Scheduled", "Published \u2705", "Killed"])
c_client = prop("Client", ["Kopi Kenangan Senja", "Skincare Lokal", "F&B Chain",
                           "Fintech App", "Internal"])
c_format = prop("Format", ["Reels", "Carousel", "Single Post", "Story", "TikTok Video",
                           "YouTube Short", "Live Session", "Static Ad Creative"])
c_pillar = prop("Content Pillar", ["Edukasi", "Hiburan", "Promosi / Sales",
                                   "Behind the Scenes", "Social Proof", "Trend-jacking"])
c_owner = prop("PIC", [], "multiPerson")
c_date = prop("Publish Date", [], "date")
c_caption = prop("Caption Status", ["Belum", "Draft", "Approved"])
c_link = prop("Drive / Asset Link", [], "url")
BOARDS.append(build_board(
    "Content Calendar", "Satu kartu = satu aset konten. Jadwal tayang, status produksi, "
    "dan approval klien di satu papan.", "\U0001F4C5",
    [c_status, c_client, c_format, c_pillar, c_owner, c_date, c_caption, c_link],
    [("Contoh: Reels Launching Produk", "\U0001F3AC",
      {"Status": "Editing", "Client": "Skincare Lokal", "Format": "Reels",
       "Content Pillar": "Promosi / Sales", "Publish Date": 1797552000000,
       "Caption Status": "Draft"}, False),
     ("Contoh: Carousel Tips Mingguan", "\U0001F4F1",
      {"Status": "Ideation \U0001F4A1", "Client": "Kopi Kenangan Senja", "Format": "Carousel",
       "Content Pillar": "Edukasi", "Publish Date": 1797811200000,
       "Caption Status": "Belum"}, False),
     ("Contoh: TikTok Trend-jack", "\U0001F3B5",
      {"Status": "Scheduled", "Client": "Fintech App", "Format": "TikTok Video",
       "Content Pillar": "Trend-jacking", "Publish Date": 1798064000000,
       "Caption Status": "Approved"}, False)],
    [("Kalender Tayang", "calendar", "", ["Status", "Client", "Format", "Content Pillar"]),
     ("Produksi (Board)", "board", "Status", ["Client", "Format", "PIC", "Publish Date"]),
     ("Per Klien", "board", "Client", ["Status", "Format", "Publish Date"]),
     ("Semua Aset (Table)", "table", "", ["Client", "Format", "Content Pillar",
                                         "Publish Date", "Caption Status"]),
     ("Galeri Konten", "gallery", "", ["Client", "Format", "Status"])]))

# 3. Client Retainer & Deliverables
d_client = prop("Client", ["Kopi Kenangan Senja", "Skincare Lokal", "F&B Chain", "Fintech App"])
d_deliv = prop("Deliverable", ["12 Feed Posts", "8 Reels", "4 TikTok Videos", "Daily Story",
                               "Monthly Report", "Community Management", "Paid Ads Setup"])
d_month = prop("Period", ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
                          "Agustus", "September", "Oktober", "November", "Desember"])
d_status = prop("Status", ["Not Started", "In Progress", "Submitted", "Approved \u2705", "Overdue \U0001F534"])
d_review = prop("Client Feedback", ["Belum Direview", "Revisi", "OK / Approved"])
d_amt = prop("Invoice Amount (IDR)", [], "number")
d_paid = prop("Payment Status", ["Unbilled", "Invoiced", "Paid \u2705"])
BOARDS.append(build_board(
    "Client Retainer & Deliverables", "Kontrak bulanan vs realisasi. Pantau deliverable, "
    "approval klien, dan status pembayaran.", "\U0001F4CB",
    [d_client, d_deliv, d_month, d_status, d_review, d_amt, d_paid],
    [("Contoh: 12 Feed Posts - Skincare Lokal", "\U0001F4C4",
      {"Client": "Skincare Lokal", "Deliverable": "12 Feed Posts", "Period": "Januari",
       "Status": "In Progress", "Client Feedback": "Belum Direview", "Payment Status": "Invoiced"}, False),
     ("Contoh: 8 Reels - Kopi Kenangan Senja", "\U0001F3AC",
      {"Client": "Kopi Kenangan Senja", "Deliverable": "8 Reels", "Period": "Januari",
       "Status": "Submitted", "Client Feedback": "Revisi", "Payment Status": "Paid \u2705"}, False)],
    [("Progress (Board)", "board", "Status", ["Client", "Deliverable", "Period", "Payment Status"]),
     ("Per Klien", "board", "Client", ["Deliverable", "Status", "Payment Status"]),
     ("Rekap (Table)", "table", "", ["Client", "Deliverable", "Period", "Status",
                                     "Invoice Amount (IDR)", "Payment Status"])]))

# 4. Production Tracker (shoot & editing)
pr_status = prop("Production Stage", ["Brief Masuk", "Script Ready", "Talent / Lokasi Booked",
                                      "Shooting", "Editing", "Internal QC", "Delivered \u2705"])
pr_type = prop("Jenis Produksi", ["Photo Shoot", "Video Shoot", "Reels Batch",
                                  "Live Streaming", "Podcast", "Motion Graphic"])
pr_client = prop("Client", ["Kopi Kenangan Senja", "Skincare Lokal", "F&B Chain",
                            "Fintech App", "Internal"])
pr_pic = prop("Talent / Crew PIC", [], "multiPerson")
pr_shot = prop("Shoot Date", [], "date")
pr_due = prop("Delivery Deadline", [], "date")
pr_risk = prop("Blockers", ["Tidak ada", "Talent belum confirm", "Lokasi belum fix",
                            "Aset klien kurang", "Revisi berulang"])
BOARDS.append(build_board(
    "Production Tracker", "Alur produksi dari brief sampai aset dikirim ke klien.", "\U0001F3A5",
    [pr_status, pr_type, pr_client, pr_pic, pr_shot, pr_due, pr_risk],
    [("Contoh: Batch Reels Q1", "\U0001F3AC",
      {"Production Stage": "Shooting", "Jenis Produksi": "Reels Batch",
       "Client": "Skincare Lokal", "Shoot Date": 1797552000000,
       "Delivery Deadline": 1798064000000, "Blockers": "Tidak ada"}, False),
     ("Contoh: Photo Shoot Menu Baru", "\U0001F4F8",
      {"Production Stage": "Script Ready", "Jenis Produksi": "Photo Shoot",
       "Client": "F&B Chain", "Shoot Date": 1797811200000,
       "Delivery Deadline": 1798329600000, "Blockers": "Lokasi belum fix"}, False)],
    [("Kanban Produksi", "board", "Production Stage", ["Client", "Jenis Produksi", "Shoot Date", "Blockers"]),
     ("Jadwal Shooting", "calendar", "", ["Client", "Jenis Produksi", "Production Stage"]),
     ("Deadline (Table)", "table", "", ["Client", "Production Stage", "Delivery Deadline", "Blockers"])]))

# 5. Campaign Performance
k_campaign = prop("Campaign", ["Launching Produk", "Ramadan Sale", "Always-On Awareness",
                               "KOL Seeding", "Lead Gen"])
k_client = prop("Client", ["Kopi Kenangan Senja", "Skincare Lokal", "F&B Chain", "Fintech App"])
k_channel = prop("Channel", ["Instagram", "TikTok", "YouTube", "Facebook", "LinkedIn"])
k_status = prop("Status", ["Planning", "Live \U0001F525", "Paused", "Completed", "Reported \u2705"])
k_budget = prop("Budget (IDR)", [], "number")
k_spend = prop("Spend (IDR)", [], "number")
k_reach = prop("Reach", [], "number")
k_er = prop("Engagement Rate (%)", [], "number")
k_lead = prop("Leads / Conversions", [], "number")
k_report = prop("Report Due", [], "date")
BOARDS.append(build_board(
    "Campaign & Performance", "Satu baris = satu kampanye per channel. Bandingkan budget vs hasil.",
    "\U0001F4C8",
    [k_campaign, k_client, k_channel, k_status, k_budget, k_spend, k_reach, k_er, k_lead, k_report],
    [("Contoh: Ramadan Sale - Skincare", "\U0001F319",
      {"Campaign": "Ramadan Sale", "Client": "Skincare Lokal", "Channel": "TikTok",
       "Status": "Live \U0001F525", "Budget (IDR)": 45000000, "Spend (IDR)": 28750000,
       "Reach": 412000, "Engagement Rate (%)": 6.4, "Leads / Conversions": 318,
       "Report Due": 1798329600000}, False),
     ("Contoh: Launching - F&B Chain", "\U0001F680",
      {"Campaign": "Launching Produk", "Client": "F&B Chain", "Channel": "Instagram",
       "Status": "Completed", "Budget (IDR)": 60000000, "Spend (IDR)": 58200000,
       "Reach": 883000, "Engagement Rate (%)": 8.1, "Leads / Conversions": 742,
       "Report Due": 1797552000000}, False)],
    [("Status Kampanye", "board", "Status", ["Client", "Channel", "Budget (IDR)", "Spend (IDR)"]),
     ("Per Channel", "board", "Channel", ["Client", "Status", "Reach", "Engagement Rate (%)"]),
     ("Performa (Table)", "table", "", ["Client", "Campaign", "Channel", "Reach",
                                        "Engagement Rate (%)", "Leads / Conversions", "Spend (IDR)"]),
     ("Report Deadline", "calendar", "", ["Client", "Status", "Report Due"])]))

# 6. Team & Capacity
t_name = prop("Anggota Tim", ["Social Media Specialist", "Content Writer", "Videographer",
                              "Video Editor", "Graphic Designer", "Ads Specialist",
                              "Account Manager", "Intern"])
t_role = prop("Divisi", ["Content", "Production", "Performance", "Account", "Creative"])
t_load = prop("Beban Minggu Ini", ["Ringan", "Normal", "Penuh", "Overload \U0001F534"])
t_status = prop("Availability", ["Available", "On Shoot", "On Leave", "Freelance / Part-time"])
t_skill = prop("Skill Utama", ["Copywriting", "Video Editing", "Motion Graphic",
                               "Paid Ads", "Photography", "Community Handling"], "multiSelect")
BOARDS.append(build_board(
    "Team & Capacity", "Siapa pegang apa dan seberapa penuh minggu ini. "
    "Dipakai saat assign konten baru.", "\U0001F465",
    [t_name, t_role, t_load, t_status, t_skill],
    [("Contoh: Social Media Specialist", "\U0001F469\u200D\U0001F4BB",
      {"Anggota Tim": "Social Media Specialist", "Divisi": "Content",
       "Beban Minggu Ini": "Penuh", "Availability": "Available"}, False),
     ("Contoh: Video Editor", "\U0001F3AC",
      {"Anggota Tim": "Video Editor", "Divisi": "Production",
       "Beban Minggu Ini": "Overload \U0001F534", "Availability": "Available"}, False)],
    [("Divisi (Board)", "board", "Divisi", ["Anggota Tim", "Beban Minggu Ini", "Availability"]),
     ("Kapasitas", "board", "Beban Minggu Ini", ["Anggota Tim", "Divisi", "Availability"]),
     ("Daftar Tim (Table)", "table", "", ["Divisi", "Availability", "Skill Utama"])]))

# 7. Agency OKRs
o_obj = prop("Objective", ["Naikkan Retainer Revenue 30%", "Kurangi Churn Klien",
                           "Standarisasi Proses Produksi", "Naikkan Kualitas Kreatif"])
o_kr = prop("Key Result", ["Tambah 3 klien retainer", "Invoice tepat waktu 95%",
                           "Turnaround konten < 5 hari", "ER rata-rata +20%",
                           "SOP produksi untuk 4 layanan"])
o_quarter = prop("Quarter", ["Q1", "Q2", "Q3", "Q4"])
o_status = prop("Status", ["Not Started", "On Track", "At Risk", "Achieved \u2705"])
o_prog = prop("Progress (%)", [], "number")
BOARDS.append(build_board(
    "Agency OKRs", "Target kuartalan agency dan key result-nya.", "\U0001F3AF",
    [o_obj, o_kr, o_quarter, o_status, o_prog],
    [("Contoh: Tambah 3 klien retainer", "\U0001F4B0",
      {"Objective": "Naikkan Retainer Revenue 30%", "Key Result": "Tambah 3 klien retainer",
       "Quarter": "Q1", "Status": "On Track", "Progress (%)": ""}, False)],
    [("Status OKR", "board", "Status", ["Objective", "Key Result", "Quarter", "Progress (%)"]),
     ("Per Quarter", "board", "Quarter", ["Objective", "Status", "Progress (%)"])]))

# 8. Welcome / onboarding
w_title = prop("Topik", ["Mulai", "Workflow", "Tips"])
w_cards = [
    ("Selamat datang di Petakan Studio", "\U0001F44B", {"Topik": "Mulai"}, False),
    ("Pilih template agency di sidebar kiri", "\U0001F9F1", {"Topik": "Mulai"}, False),
    ("Pipeline > Retainer > Content > Produksi > Report", "\U0001F517", {"Topik": "Workflow"}, False),
    ("Gunakan view Calendar untuk jadwal tayang", "\U0001F4C5", {"Topik": "Workflow"}, False),
    ("Assign PIC sebelum status masuk Produksi", "\U0001F464", {"Topik": "Tips"}, False),
    ("Setiap aset wajib punya tanggal tayang", "\U0001F4CC", {"Topik": "Tips"}, False),
]
BOARDS.append(build_board(
    "Welcome to Petakan Studio", "Panduan singkat memakai papan untuk operasional social media agency.",
    "\u2b50", [w_title], w_cards,
    [("Onboarding", "board", "Topik", ["Topik"]),
     ("Semua", "table", "", ["Topik"])]))


def main():
    if os.path.isdir(SRC):
        for f in os.listdir(SRC):
            path = os.path.join(SRC, f)
            if os.path.isdir(path):
                for g in os.listdir(path):
                    os.remove(os.path.join(path, g))
                os.rmdir(path)
            else:
                os.remove(path)
    os.makedirs(SRC, exist_ok=True)

    version = {"version": 2, "date": 1797552000000}
    with open(os.path.join(SRC, "version.json"), "w") as fh:
        json.dump(version, fh)

    order = {}
    for bid, lines in BOARDS:
        d = os.path.join(SRC, bid)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "board.jsonl"), "w") as fh:
            for line in lines:
                fh.write(json.dumps(line, ensure_ascii=False) + "\n")
        order[bid] = len(lines)

    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("version.json", json.dumps(version))
        for bid in order:
            with open(os.path.join(SRC, bid, "board.jsonl"), "rb") as fh:
                z.writestr(f"{bid}/board.jsonl", fh.read())

    print(f"wrote {OUT} with {len(order)} boards")
    for bid, n in order.items():
        print(f"  {bid}  {n} lines")


if __name__ == "__main__":
    main()
