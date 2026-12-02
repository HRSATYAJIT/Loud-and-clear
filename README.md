# Loud and Clear

Anonymous head-office survey. Streamlit app, Google Sheet as the store,
Google Cloud Run as the host, Cloudflare in front, GoDaddy domain.

```
app.py                        the survey
requirements.txt              pinned dependencies
Dockerfile                    Cloud Run container
.streamlit/config.toml        theme + server settings
.streamlit/secrets.toml.example   copy to secrets.toml for local runs
```

## Before you deploy

- `CYCLE` at the top of `app.py` is `2026-12`. Bump it each round so cuts stay separable.
- `DEPARTMENTS` is the nine-item list you supplied. Changing it later is safe; existing rows keep their old label.
- The GO DESi logo is not in the header. Streamlit can't take raw SVG in the page
  chrome, so drop the logo in as a PNG via `st.image` or `st.logo` once you have it.

---

# Part 1 — The Google Sheet

**1.1** Create a new Google Sheet called `Loud and Clear responses`.

**1.2** Copy its ID from the URL. In
`https://docs.google.com/spreadsheets/d/1AbC...XyZ/edit`
the ID is the `1AbC...XyZ` part.

**1.3** Go to [console.cloud.google.com](https://console.cloud.google.com) and
create a project called `loud-and-clear`.

**1.4** In that project, enable the **Google Sheets API**
(APIs & Services → Library → search "Google Sheets API" → Enable).

**1.5** Create a service account: IAM & Admin → Service Accounts → Create.
Name it `survey-writer`. Skip the optional role-granting steps.

**1.6** Open the service account → Keys → Add Key → Create new key → **JSON**.
A file downloads. Keep it; it is the only copy.

**1.7** Open that JSON and find `client_email` — something like
`survey-writer@loud-and-clear.iam.gserviceaccount.com`.

**1.8** Back in the Sheet, click **Share**, paste that address, give it **Editor**,
and untick "Notify people". The app writes as this service account, not as you.

---

# Part 2 — Local test run

Confirm the write path works before you spend time on hosting.

**2.1** Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`.

**2.2** Fill it in: `sheet_id` is from step 1.2; everything under
`[gcp_service_account]` comes from the downloaded JSON, field for field.
The `private_key` must keep its `\n` sequences exactly as they appear in the JSON,
inside double quotes.

**2.3** Run it:

```bash
pip install -r requirements.txt
streamlit run app.py
```

**2.4** Open http://localhost:8501, complete the survey, and check that a row
lands in the Sheet. If it does, everything downstream is just plumbing.

A write failure shows the respondent a short error on the final screen and asks
them to report it without repeating their answers. Watch for that line during
testing — it means the Sheet permission in step 1.8 didn't take.

---

# Part 3 — Deploy to Cloud Run

**3.1** Install the gcloud CLI from
[cloud.google.com/sdk/docs/install](https://cloud.google.com/sdk/docs/install), then:

```bash
gcloud auth login
gcloud config set project loud-and-clear
gcloud services enable run.googleapis.com cloudbuild.googleapis.com secretmanager.googleapis.com
```

**3.2** Put the secrets file into Secret Manager rather than the image. Never
bake credentials into a container.

```bash
gcloud secrets create survey-secrets --data-file=.streamlit/secrets.toml
```

**3.3** Deploy, mounting that secret where Streamlit expects to find it:

```bash
gcloud run deploy loud-and-clear \
  --source . \
  --region asia-south1 \
  --allow-unauthenticated \
  --min-instances 1 \
  --max-instances 10 \
  --memory 512Mi \
  --session-affinity \
  --update-secrets=/app/.streamlit/secrets.toml=survey-secrets:latest
```

Three of those flags matter:

- `--session-affinity` pins a respondent to one container. Without it, Streamlit's
  websocket can land on a different instance mid-survey and the person loses their answers.
- `--min-instances 1` keeps one container warm. On zero, the first respondent of
  the morning waits roughly 10 seconds for a cold start and many will close the tab.
  This is the one line that costs money — about $9 to $12 a month in `asia-south1`.
- `asia-south1` is Mumbai. Keep it close to Bengaluru.

**3.4** The command prints a URL ending in `.run.app`. Open it and complete one
test response end to end.

**3.5** Clear your test rows from the Sheet before launch.

---

# Part 4 — Domain, via GoDaddy and Cloudflare

**4.1** Buy the domain at GoDaddy, or use a subdomain of `godesi.in` if you have
access to it. A subdomain is better: respondents already trust the parent domain.

**4.2** Add the domain to Cloudflare: dash.cloudflare.com → Add a site → choose
the Free plan → it scans existing DNS records.

**4.3** Cloudflare shows two nameservers. In GoDaddy: My Products → DNS →
Nameservers → Change → "I'll use my own nameservers" → paste both. Propagation is
usually under an hour but can take 24.

**4.4** Map the domain to Cloud Run. In Google Cloud:
Cloud Run → Manage custom domains → Add mapping → pick `loud-and-clear` → enter
e.g. `loudandclear.godesi.in`. Google gives you DNS records to add.

**4.5** Add those records in Cloudflare DNS with the proxy **off** (grey cloud,
not orange) while the certificate is issued. Google cannot validate the domain
through Cloudflare's proxy.

**4.6** Once Cloud Run shows the certificate as active, you may turn the orange
proxy on if you want Cloudflare's DDoS protection. Test the survey again
afterwards — Cloudflare's proxy sometimes needs **Network → WebSockets** enabled,
and Streamlit will not work without websockets.

---

# Part 5 — Launch

Share the link. Reminders on day 0, day 1 and day 3. Close at 72 hours.

## Reading results

The Sheet is the record. Columns are `submitted_on`, `cycle`, `gender`,
`department`, `tenure`, `enps`, the twenty item scores, and `open_text`.

eNPS for the cycle, pasted into any empty cell:

```
=ROUND(
  100*COUNTIFS(F:F,">=9",B:B,"2026-12")/COUNTIFS(F:F,">=0",B:B,"2026-12")
  - 100*COUNTIFS(F:F,"<=6",B:B,"2026-12")/COUNTIFS(F:F,">=0",B:B,"2026-12")
)
```

Department cut with the five-response floor applied:

```
=QUERY(responses!A:Z,
  "select D, count(D), avg(F) where B = '2026-12' group by D having count(D) >= 5", 1)
```

## Anonymity

`app.py` never reads or stores a name, an email, an employee id, an IP address,
or a submission time beyond the date. Submission time plus a small department is
itself a weak identifier, which is why the clock time is discarded.

Two things are true that you should be able to say out loud if asked:

- **Cloud Run request logs record IP addresses** at the infrastructure layer, as
  every web server does. They are not written to the Sheet and are not joined to
  responses. If you want them gone, add a log exclusion filter in
  Cloud Logging for the `loud-and-clear` service. Do this before launch if you
  intend to claim no IP is retained anywhere.
- **Anyone with edit access to the Sheet sees every raw response**, including the
  free text. Keep that access to the smallest possible group and say who is in it.

The five-response floor must apply to the **combination** of department, gender and
tenure, not to each column separately. Kiosk, Finance and HR are small enough that
the three together will identify individuals. Publish gender only at whole-company
level.
