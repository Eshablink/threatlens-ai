"""Record the real public ThreatLens deployment; no mock UI or fabricated data."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import subprocess, time, csv, json

URL = "https://eshablink.github.io/threatlens-ai/"
OUT = Path("public/demo.mp4")
OUT.parent.mkdir(exist_ok=True)
CAPTURE = Path("demo_capture")
CAPTURE.mkdir(exist_ok=True)

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(
        viewport={"width": 1440, "height": 900}, device_scale_factor=1,
        record_video_dir=str(CAPTURE), record_video_size={"width": 1440, "height": 900},
        accept_downloads=True,
    )
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    response = page.goto(URL, wait_until="domcontentloaded", timeout=30000)
    assert response and response.ok and page.url.startswith(URL)
    page.get_by_role("button", name="View event windows").wait_for()
    tour = page.get_by_role("button", name="Skip tour")
    if tour.is_visible():
        tour.click()

    def caption(number, title, subtitle):
        # Recording-only overlay; not written to the application.
        page.evaluate("""([num,title,subtitle]) => {
            let panel=document.getElementById('recording-caption');
            if(!panel){panel=document.createElement('div');panel.id='recording-caption';
                Object.assign(panel.style,{position:'fixed',bottom:'24px',left:'50%',transform:'translateX(-50%)',
                    zIndex:2147483647,width:'min(1080px, calc(100% - 48px))',padding:'15px 22px',
                    boxSizing:'border-box',background:'#07111f',color:'#f0f6fc',
                    border:'1px solid #37626b',borderLeft:'5px solid #4ad4d0',
                    borderRadius:'10px',boxShadow:'0 6px 28px #0009',fontFamily:'system-ui,sans-serif',
                    pointerEvents:'none'});document.body.append(panel);}
            panel.replaceChildren();
            let h=document.createElement('div');h.textContent=num+'  /  '+title;
            Object.assign(h.style,{fontSize:'20px',fontWeight:'700',color:'#62e0da',marginBottom:'4px'});
            let t=document.createElement('div');t.textContent=subtitle;
            Object.assign(t.style,{fontSize:'16px',lineHeight:'1.35',color:'#f0f6fc'});
            panel.append(h,t);
        }""", [number,title,subtitle])
        print(f"Recorded {number}: {title}", flush=True)

    def hold(seconds):
        page.wait_for_timeout(seconds * 1000)

    page.get_by_role("button", name="Load sample").click()
    assert "840" in page.get_by_role("button",name="View event windows").inner_text()
    caption("01","ThreatLens AI  |  Security analytics & machine learning",
            "A browser-only portfolio project by Esha Dabbara. Synthetic security events, no login or backend.")
    hold(10)

    page.get_by_role("button",name="View flagged events").click()
    page.get_by_text("176 matching records",exact=False).wait_for()
    caption("02","Investigate flagged events",
            "KPI cards open filtered event records. Search by event ID, IP address, host or detection rule.")
    hold(9)
    page.get_by_role("button",name="Investigate EVT-10014").click()
    page.get_by_role("dialog",name="Event investigation").wait_for()
    caption("03","Evidence-based alert triage",
            "Inspect the anomaly score, matched rule, MITRE ATT&CK context and suggested defensive next steps.")
    hold(11)
    page.get_by_role("button",name="Close",exact=True).click()

    page.get_by_role("button",name="Model lab",exact=True).click()
    page.get_by_role("heading",name="Model lab",exact=True).wait_for()
    caption("04","Measured model performance",
            "Isolation Forest: 68.9% precision, 52.1% recall, 59.3% F1 on an independent synthetic holdout.")
    hold(10)
    page.get_by_role("heading",name="Model comparison",exact=True).scroll_into_view_if_needed()
    caption("05","Compare a statistical baseline",
            "A max absolute z-score baseline achieved 95.9% F1 here. Synthetic results do not establish real-world accuracy.")
    hold(9)
    page.get_by_role("button",name="Methodology",exact=True).click()
    page.get_by_role("heading",name="Methodology",exact=True).wait_for()
    page.get_by_role("heading",name="Project architecture").scroll_into_view_if_needed()
    caption("06","Reproducible pipeline",
            "Python trains and exports the model; TypeScript scores events locally. Thresholds are selected on separate validation data.")
    hold(8)

    page.get_by_role("button",name="Overview",exact=True).click()
    page.locator("input[type=file]").set_input_files({"name":"demo-windows.csv","mimeType":"text/csv","buffer":
        b"id,timestamp,source,host,failed_logins,unique_ports,requests,bytes_kb,off_hours\na,2026-12-19T00:00:00Z,192.0.2.1,auth,30,3,4,5,0\nb,2026-12-19T01:00:00Z,192.0.2.2,api,0,2,40,12,0\nc,2026-12-19T02:00:00Z,192.0.2.3,api,0,35,15,100,1\n"})
    page.get_by_text("Local CSV",exact=True).wait_for()
    caption("07","Import a CSV locally",
            "A three-window synthetic CSV is analyzed in the browser. Imported files are never sent to a server.")
    hold(8)
    page.get_by_role("button",name="Load sample").click()
    with page.expect_download() as info:
        page.get_by_role("button",name="Export",exact=True).click()
    with open(info.value.path()) as f:
        assert len(list(csv.DictReader(f)))==840
    caption("08","Explore the live app",
            "Export event results as CSV. Try the public demo: eshablink.github.io/threatlens-ai/")
    hold(9)
    assert not errors, errors
    video = page.video
    context.close()
    source = video.path()
    browser.close()

subprocess.run(["ffmpeg","-y","-loglevel","error","-i",str(source),
    "-c:v","libx264","-preset","fast","-crf","23","-pix_fmt","yuv420p",
    "-movflags","+faststart","-an",str(OUT)], check=True)
probe = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries",
    "format=duration,size:stream=codec_name,width,height","-of","json",str(OUT)]))
duration=float(probe["format"]["duration"])
assert 60 <= duration <= 90, probe
assert OUT.stat().st_size < 20_000_000, "Video exceeds 20 MB"
print("Verified MP4:",json.dumps(probe),flush=True)
