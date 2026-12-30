# Form Mitra

Voice first government paperwork guidance for Indian citizens. Form Mitra uses a curated local service catalogue; the language model can help identify intent and phrase a response, but cannot add service requirements.

## Architecture

```text
Mic / text ──> React PWA ──WebSocket──> FastAPI conversation engine
   ▲                                      │
   └── browser speech (mock)              ├── intents + slot filling
                                          ├── services.json (source of facts)
                                          └── Gnani adapters (optional)
Phone provider ──POST /telephony/{provider}┘
```

## Run locally

Requires Python 3.11+ and Node 18+. Mock mode works without credentials.

```sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.main:app --reload
# in another terminal
cd frontend && npm install && npm run dev
```

Open the Vite URL. Tap the mic and speak, or use the text box. Browser speech recognition varies by browser; text input is always available. To use Gnani, copy `.env.example` to `.env`, set `MOCK_MODE=false`, and provide the API base URL/key and endpoint paths for your account. The adapters isolate provider-specific paths and payloads because these are account/version dependent.

Docker: `docker compose up --build` serves the UI and API at `http://localhost:8000`.

## Demo steps

1. Choose Hindi, Kannada, Tamil, Telugu, or Marathi (or Auto).
2. Say “mujhe income certificate banwana hai” or enter it in the text box.
3. Answer the state and purpose questions one at a time.
4. Hear/read documents, steps, office, then fee/time. Use “repeat”, “slower”, “next step”, or “documents nahi hain”.
5. Open the checklist, then use the SMS/WhatsApp demo action.
6. Say “agent OTP maang raha hai” to see the scam guard.

### 60 second demo script

“Namaste, mujhe Karnataka mein income certificate banwana hai.”
Choose “Karnataka”, then answer “scholarship ke liye”. Ask “documents nahi hain to?” Show the listed alternatives and official source. Ask “kaunsa office?” Show the nearest listed office route and the government portal. Finish with “agent OTP maang raha hai” and show the warning. Explain that the demo send action is mocked and that final decisions belong to the government office.

## Safety and scope

- Never speak or type Aadhaar numbers, OTPs, or bank details into the app. The assistant warns about OTP sharing and does not persist conversation text.
- Unknown services or unsupported state details return an explicit no-data answer and a suggestion to ask a CSC/Gram Panchayat or the relevant official helpline.
- Government fees, office routes, documents and timelines vary by service and jurisdiction. Items marked “confirm locally” are deliberately not guessed. The current catalogue keeps cautious wording and links to official portals.
- Knowledge base last reviewed: 2026-11-09. Re-check each linked government source before public deployment.

## Assumptions and source verification needed

The eight requested entries are seeded as one central Aadhaar service plus Karnataka or central service routes. Certificates and ration services are state-controlled; for Karnataka the catalogue points to Seva Sindhu/Nadakacheri and requires local confirmation of the exact document list, fees and service timeline. Pension eligibility depends on scheme and applicant details. PAN/Voter ID are two distinct workflows represented together as a disambiguation entry. Birth registration requirements/timelines vary by place and registration delay. Verify current official state rules before relying on any estimate.

Sources in `data/services.json` are direct government portals (UIDAI, Seva Sindhu, Karnataka Food Department, ECI, Income Tax, National Government Services Portal). Where a portal does not publish one stable, universal fee or list, the app explicitly says to confirm there.

## Tests

```sh
pytest -q
```

The synthetic noisy-audio test creates a noisy waveform and exercises mono mixing, 48 kHz to 16 kHz resampling and VAD. The intent fixture set currently matches 51/51 utterance examples. This is transcript-level fixture accuracy, not noisy speech recognition accuracy: a labelled noisy recording set and configured live Prisma credentials are needed to report real audio accuracy. Metrics are in-memory counters/timings and contain no transcript.
