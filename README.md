# 🌍 Multilingual Task Greeter

A Streamlit app that greets users in multiple languages using Groq AI.
Automatically deployed to AWS ECS via GitHub Actions CI/CD.

---

## 🗺️ Architecture

```
You push code to GitHub
        │
        ▼
GitHub Actions runs automatically
        │
        ├── ✅ JOB 1: TEST
        │       └── Lint & check imports
        │
        ├── 🐳 JOB 2: BUILD
        │       └── Build Docker image → Push to AWS ECR
        │
        └── 🚀 JOB 3: DEPLOY
                └── Update ECS task → Deploy new container → App is LIVE!
```

---

## 🚀 Quick Start (Local)

```bash
# Build
docker build -t streamlit-greeter .

# Run
docker run -p 8501:8501 -e GROQ_API_KEY=your_key streamlit-greeter

# Open browser
http://localhost:8501
```

---

## ⚙️ CI/CD Setup (One Time Only)

### Step 1 — Create GitHub Repository

1. Go to [github.com](https://github.com) → Sign in
2. Click **"New repository"**
3. Name it `streamlit-greeter`
4. Click **"Create repository"**

### Step 2 — Push Your Code to GitHub

Open CMD in your `streamlit-greeter` folder and run:

```bash
git init
git add .
git commit -m "first commit"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/streamlit-greeter.git
git push -u origin main
```

### Step 3 — Add GitHub Secrets

Go to your GitHub repo → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**

Add these 3 secrets:

| Secret Name | Value |
|-------------|-------|
| `AWS_ACCESS_KEY_ID` | Your AWS access key |
| `AWS_SECRET_ACCESS_KEY` | Your AWS secret key |
| `GROQ_API_KEY` | Your Groq API key |

#### How to get AWS Keys:
1. Go to [AWS Console](https://console.aws.amazon.com)
2. Click your name (top right) → **Security credentials**
3. Scroll to **Access keys** → **Create access key**
4. Copy both keys

### Step 4 — Set Up AWS (One Time)

Run these commands with AWS CLI:

```bash
# Set variables
export AWS_REGION=us-east-1
export AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

# Create ECR repo
aws ecr create-repository --repository-name streamlit-greeter --region $AWS_REGION

# Create ECS cluster
aws ecs create-cluster --cluster-name streamlit-cluster --region $AWS_REGION

# Store Groq key in AWS Secrets Manager
aws secretsmanager create-secret \
  --name groq-api-key \
  --secret-string '{"GROQ_API_KEY":"your_key_here"}' \
  --region $AWS_REGION
```

---

## 🔄 How CI/CD Works After Setup

```
Every time you push to GitHub main branch:

git add .
git commit -m "updated app"
git push

          ↓ GitHub Actions runs automatically (5-10 mins)

✅ Tests pass → 🐳 Docker built → 📤 Pushed to ECR → 🚀 Deployed to ECS
```

That's it! Your app updates automatically on AWS every time you push code!

---

## 📁 Project Structure

```
streamlit-greeter/
├── .github/
│   └── workflows/
│       └── deploy.yml      ← CI/CD pipeline
├── app.py                  ← Streamlit app
├── Dockerfile              ← Docker config
├── requirements.txt        ← Python packages
├── .dockerignore           ← Files to ignore
└── README.md               ← This file
```

---

## 💰 AWS Cost Estimate

| Resource | Cost/month |
|----------|-----------|
| ECS Fargate | ~$10-15 |
| ECR Storage | ~$0.10 |
| **Total** | **~$15/mo** |
