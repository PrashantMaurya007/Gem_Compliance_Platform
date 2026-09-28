# Deployment Guide: CPCL GeM Bid Compliance Platform on Vercel

This guide provides step-by-step instructions to deploy the Compliance Platform to Vercel.

## 🚀 Overview
The application is built with FastAPI and uses the `@vercel/python` runtime. It is designed as a serverless application, meaning it is automatically available 24/7 and scales based on demand.

## 🛠️ Step-by-Step Deployment

### 1. Prepare Your Repository
Ensure your code is pushed to a GitHub, GitLab, or Bitbucket repository. The current project structure is already optimized for Vercel with the included `vercel.json`.

### 2. Connect to Vercel
1. Log in to the [Vercel Dashboard](https://vercel.com/).
2. Click **"Add New..."** $\rightarrow$ **"Project"**.
3. Import your Git repository.
4. In the **"Configure Project"** screen:
   - **Framework Preset**: Select `Other` (Vercel will detect the Python runtime from `vercel.json`).
   - **Root Directory**: Keep as `./`.

### 3. Configure Environment Variables
The backend requires several keys to function. Add these in the **"Environment Variables"** section of the Vercel project settings:

| Variable | Description | Required | Example Value |
| :--- | :--- | :--- | :--- |
| `GOOGLE_API_KEY` | API key for Gemini LLM extraction | Yes | `AIzaSy...` |
| `API_KEY` | Secret key for protecting API endpoints | Yes | `your-secure-random-string` |
| `REQUIRE_API_KEY` | Enable/Disable API key protection | Optional | `true` |
| `ALLOWED_ORIGINS` | Allowed CORS origins (comma-separated) | Optional | `https://your-domain.vercel.app` |
| `GEMINI_MODEL` | The Gemini model to use | Optional | `gemini-2.0-flash` |

### 4. Deploy
Click **"Deploy"**. Vercel will build the Python environment and deploy your FastAPI app.

## 🔍 Post-Deployment Verification

Once the deployment is complete, verify the following:

1. **Health Check**: Visit `https://your-project.vercel.app/health`. You should see:
   ```json
   { "status": "healthy", ... }
   ```
2. **UI Access**: Visit `https://your-project.vercel.app/ui`. The upload dashboard should load.
3. **Verification Test**: Upload a GST/Udyam/EPFO PDF via the UI and ensure the compliance report is generated.

## ⚠️ Important Notes for Serverless

- **24/7 Availability**: The app is available 24/7. However, because it is serverless, you may notice a "Cold Start" (a few seconds delay) if the app hasn't been used for a while.
- **Read-Only Filesystem**: The mock databases in `mock_portal_data/` are bundled with the app. They can be read but **cannot be modified** at runtime.
- **Timeouts**: Vercel functions have a maximum execution time. If you upload extremely large PDFs, the request might timeout. Keep PDFs under 10MB for best results.
- **PyMuPDF**: The app uses `pymupdf`. Vercel's runtime typically handles the binary installation via wheels, but if you encounter an `ImportError`, please contact the developer to switch to a pure-Python library like `pypdf`.
