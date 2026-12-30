# VSM Content Production website

A responsive static website with a Vercel Python serverless inquiry endpoint.

## What is included
- Compact, responsive agency website for creators and businesses.
- Eight supplied Instagram project links, with editable category and performance placeholders. No views/likes/engagement figures are invented.
- Customer inquiry form with server-side validation.
- On successful inquiry, the backend generates a PDF and an XLSX attachment and emails both to `vsm.contentproduction@gmail.com`.
- Instagram and Facebook profile links.

## Deploy on Vercel
1. Create/verify a GitHub repository and upload the contents of this folder (including `api/inquiry.py`, `requirements.txt`, and `index.html`).
2. Import the repository into Vercel as a new project and deploy.
3. In Vercel Project Settings → Environment Variables, add:
   - `SMTP_USER` = `vsm.contentproduction@gmail.com`
   - `SMTP_PASS` = a Google App Password generated for this Gmail account (not the normal Gmail password)
   - `INQUIRY_TO` = `vsm.contentproduction@gmail.com`
4. Redeploy after adding the environment variables.
5. Submit a real test inquiry on the deployed website. Confirm the PDF and XLSX arrive in the inbox; also check Spam.

## Gmail setup
- Enable 2-Step Verification on the Google account.
- Generate an App Password in Google Account → Security → App passwords (if the account supports it).
- Store the App Password only in Vercel Environment Variables. Never add it to `index.html`, GitHub, or this ZIP.

## Important limitations
- Email delivery cannot be verified until valid Gmail App Password environment variables are configured and the project is deployed.
- Each inquiry currently generates an individual PDF and XLSX email. It does not maintain a cumulative spreadsheet or database.
- The simple rate-limit and duplicate caches are in-memory and may reset between serverless invocations. For durable abuse prevention and a persistent lead register, connect a database or managed rate-limit service.
- The PDF currently uses a standard Latin font. English customer details render correctly; Devanagari/Hindi text may not render correctly in the PDF. The XLSX supports Unicode text.

## Editing portfolio entries
Open `index.html` and find the `const P = ...` project list. For each project, edit its title and category (`Creator Content` or `Business Ads`), then add actual stats and a thumbnail/video URL if available. The eight Instagram URLs are preserved. Do not enter estimated performance numbers as actual results.

## Optional WhatsApp and showreel
In `index.html`, find `const SITE={whatsapp:"",showreel:""};`.
- `whatsapp`: enter the number with country code and digits only, e.g. `91XXXXXXXXXX`.
- `showreel`: enter a publicly accessible MP4 URL if you have one.
