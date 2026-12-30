"""Opt-in production smoke tests. Synthetic data only, no load or owner credentials."""
import os, json, re, secrets
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

RESULTS=[]
FAILURES=[]
BASE=os.environ["QA_LIVE_BASE"].rstrip("/")
WIDTHS=(1440,768,390,320)
def record(name, status, **details):
    result={"check":name,"status":status,**details}
    RESULTS.append(result)
    print(json.dumps(result,ensure_ascii=True),flush=True)
    if status=="FAIL": FAILURES.append(name)
def step(name, fn):
    try:
        fn()
        record(name,"PASS")
        return True
    except Exception as e:
        # Do not emit actual form contents, account passwords, cookies or raw responses.
        record(name,"FAIL",error=str(e).split("Call log:")[0][:320])
        return False
def wait_ready(page):
    # Allow layout/fonts and lazy view transition to settle; not a load benchmark.
    page.wait_for_timeout(350)
def layout(page,name):
    for width in WIDTHS:
        page.set_viewport_size({"width":width,"height":900})
        wait_ready(page)
        r=page.evaluate("""() => {
          const root=document.documentElement;
          const overflow=[];
          if(root.scrollWidth>root.clientWidth+2){
            for(const el of document.querySelectorAll('body *')){
              const r=el.getBoundingClientRect(),s=getComputedStyle(el);
              if(r.width && r.height && r.right>root.clientWidth+2 && s.display!=='none' && s.position!=='fixed'){
                 if(overflow.length<6) overflow.push(el.tagName+'.'+String(el.className?.baseVal||el.className||'').slice(0,90));
              }
            }
          }
          return {viewport: root.clientWidth,scrollWidth:root.scrollWidth,overflow};
        }""")
        record(f"{name} / {width}px","PASS" if r["scrollWidth"]<=r["viewport"]+2 else "FAIL",**r)
    page.set_viewport_size({"width":1440,"height":900})
def go(page,path):
    response=page.goto(BASE+path,wait_until="domcontentloaded",timeout=120000)
    assert response and response.status<400, f"Navigation HTTP {response.status if response else 'no response'}"
def button(page,name):
    return page.get_by_role("button",name=name,exact=True)
def heading(page,name):
    expect(page.get_by_role("heading",name=name,exact=True).first).to_be_visible(timeout=120000)
def unique():
    return "qa_"+secrets.token_hex(5), "Qa-"+secrets.token_urlsafe(18)+"!"
def main(run):
    with sync_playwright() as p:
        browser=p.chromium.launch()
        context=browser.new_context(viewport={"width":1440,"height":900},accept_downloads=True)
        page=context.new_page()
        page.set_default_timeout(25000)
        crash=[]
        page.on("pageerror",lambda error:crash.append(str(error)[:180]))
        try: run(page)
        except Exception as e:
            record("journey","FAIL",error=str(e).split("Call log:")[0][:320],visible_problem=page.locator(".alert.error,.connection-note,.boot-state").all_text_contents()[:2])
        if crash: record("Uncaught browser exceptions","FAIL",count=len(crash),messages=crash[:5])
        else: record("Uncaught browser exceptions","PASS")
        context.close()
        browser.close()
    Path("live-e2e-report.json").write_text(json.dumps({"results":RESULTS,"failures":FAILURES},indent=2))
    print(json.dumps({"checks":len(RESULTS),"failures":FAILURES}),flush=True)
    if FAILURES: raise SystemExit(1)

def run(page):
    user,password=unique()
    go(page,"/")
    expect(button(page,"Sign in")).to_be_enabled(timeout=120000)
    layout(page,"Sign in")
    button(page,"Create an account").click()
    heading(page,"Create your account")
    layout(page,"Registration")
    if os.getenv("QA_SIGNUP")=="1":
        page.get_by_label("Username",exact=True).fill(user)
        page.get_by_label("Password",exact=True).fill(password)
        button(page,"Show password").click()
        expect(page.locator("#password")).to_have_attribute("type","text")
        button(page,"Hide password").click()
        button(page,"Create account").click()
        heading(page,"Dataset overview")
        expect(button(page,"Sign out")).to_be_visible()
        record("Create disposable account","PASS")
        button(page,"Sign out").click()
        heading(page,"Welcome back")
        expect(button(page,"Sign in")).to_be_enabled(timeout=120000)
        page.get_by_label("Username",exact=True).fill(user)
        page.get_by_label("Password",exact=True).fill(password)
        button(page,"Sign in").click()
        heading(page,"Dataset overview")
        expect(button(page,"Sign out")).to_be_visible()
        record("Sign out and registered account sign-in","PASS")
    else:
        button(page,"Sign in").click()
        page.get_by_role("button",name=re.compile("Explore sample workspace")).click()
        heading(page,"Dataset overview")
    data=b"region,revenue,quantity\nEast,100,2\nWest,75,1\nEast,125,2\nNorth,,3\n"
    upload = page.get_by_role("button",name=re.compile("Upload dataset"))
    expect(upload).to_be_enabled(timeout=120000)
    with page.expect_file_chooser(timeout=25000) as chooser:
        upload.click()
    chooser.value.set_files({"name":"qa-fixture.csv","mimeType":"text/csv","buffer":data})
    expect(page.locator(".alert.success")).to_contain_text("Dataset imported successfully.",timeout=45000)
    expect(page.get_by_text("qa-fixture",exact=False).first).to_be_visible()
    record("Upload synthetic CSV","PASS")
    nav=page.get_by_role("navigation",name="Workspace navigation")
    def view(name):
        nav.get_by_role("button",name=name,exact=True).click()
        heading(page,"Dataset overview" if name=="Overview" else name)
        layout(page,name)
    view("Overview")
    def search():
        page.get_by_label("Search table").fill("East")
        expect(page.get_by_role("table").last.get_by_text("East",exact=True)).to_have_count(2)
        page.get_by_label("Search table").clear()
    step("Search data preview",search)
    view("Datasets")
    view("Data Quality")
    view("AI Analyst")
    page.get_by_label("Group by").select_option("region")
    page.get_by_label("Numeric measure").select_option("revenue")
    button(page,"Sum by group").click()
    expect(page.get_by_role("table").get_by_text("225",exact=True)).to_be_visible(timeout=120000)
    record("Calculated region total and SQL results","PASS")
    layout(page,"Analysis result")
    view("Query History")
    expect(page.get_by_text("Total revenue by region",exact=False).first).to_be_visible()
    view("Reports")
    page.get_by_role("button",name=re.compile("Generate PDF")).click()
    expect(page.locator(".alert.success")).to_contain_text("Report generated.",timeout=45000)
    def pdf():
        link=page.get_by_role("link",name=re.compile("Download")).first
        response=page.request.get(BASE+link.get_attribute("href"),timeout=120000)
        assert response.ok and response.body().startswith(b"%PDF"), "Expected PDF response"
    step("Generate and retrieve PDF",pdf)
    layout(page,"Reports with PDF")
    nav.get_by_role("button",name="Datasets",exact=True).click()
    # Delete only our just-created, explicitly selected synthetic dataset.
    expect(page.locator(".heading p")).to_contain_text("qa-fixture")
    page.once("dialog",lambda d:d.accept())
    button(page,"Delete dataset").click()
    expect(page.locator(".alert.success")).to_contain_text("Dataset deleted.",timeout=45000)
    record("Delete only QA dataset","PASS")
    button(page,"Sign out").click()
    heading(page,"Welcome back")
    record("Session logout","PASS")

if __name__=="__main__": main(run)
