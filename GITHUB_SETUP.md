# How to Push to GitHub

Your local repository is ready! Follow these steps to push it to GitHub.

## Option 1: Create Repository via GitHub Website (Recommended)

### Step 1: Create New Repository on GitHub

1. Go to [https://github.com/new](https://github.com/new)
2. Fill in the details:
   - **Repository name**: `image-validation-tool`
   - **Description**: "AI-powered tool for validating product images match their item names"
   - **Visibility**:
     - ✅ **Private** (recommended for internal tools)
     - ⬜ Public (only if approved for open source)
   - **DO NOT** initialize with README, .gitignore, or license (we already have these)
3. Click **"Create repository"**

### Step 2: Push Your Local Code

GitHub will show you instructions. Use the **"push an existing repository"** section:

```bash
cd ~/image-validation-tool

# Add GitHub as remote (replace YOUR_USERNAME with your actual GitHub username)
git remote add origin https://github.com/YOUR_USERNAME/image-validation-tool.git

# Push to GitHub
git branch -M main
git push -u origin main
```

### Step 3: Verify

Visit your repository at:
```
https://github.com/YOUR_USERNAME/image-validation-tool
```

You should see:
- ✅ README.md displayed on the homepage
- ✅ All files listed
- ✅ 1 commit

## Option 2: Create Repository via GitHub CLI

If you have `gh` CLI installed:

```bash
cd ~/image-validation-tool

# Create repository (choose private or public)
gh repo create image-validation-tool --private --source=. --remote=origin

# Push code
git push -u origin main
```

## Option 3: Create Repository via Git Command

```bash
cd ~/image-validation-tool

# Add remote (replace YOUR_USERNAME)
git remote add origin git@github.com:YOUR_USERNAME/image-validation-tool.git

# Push
git branch -M main
git push -u origin main
```

## Sharing with Your Team

### For DoorDash Internal Team

1. **Create as a private repository** under your personal account OR
2. **Create under DoorDash org** (if you have access):
   - Go to [https://github.com/organizations/doordash/repositories/new](https://github.com/organizations/doordash/repositories/new)
   - Follow same steps as above
   - Your team will have automatic access

### Add Collaborators

1. Go to repository Settings → Collaborators
2. Click "Add people"
3. Enter team members' GitHub usernames
4. Choose permission level:
   - **Read**: Can view and clone
   - **Write**: Can push changes
   - **Admin**: Full control

### Share the Link

Once pushed, share with your team:
```
Repository: https://github.com/YOUR_USERNAME/image-validation-tool

Quick Start:
git clone https://github.com/YOUR_USERNAME/image-validation-tool.git
cd image-validation-tool
pip install -r requirements.txt
streamlit run image_validation_tool_v2.py
```

## Updating the Repository

When you make changes:

```bash
cd ~/image-validation-tool

# See what changed
git status

# Stage changes
git add .

# Commit
git commit -m "Description of changes"

# Push to GitHub
git push
```

## Troubleshooting

### "Permission denied" error

**Using HTTPS?** GitHub may ask for credentials:
- Username: Your GitHub username
- Password: Use a **Personal Access Token** (not your password)
  - Create at: https://github.com/settings/tokens
  - Select scopes: `repo` (full control of private repositories)

**Using SSH?** Set up SSH keys:
- Guide: https://docs.github.com/en/authentication/connecting-to-github-with-ssh

### "Repository already exists" error

The remote repository name is taken. Either:
1. Use a different name (e.g., `image-validation-audit-tool`)
2. Delete the existing repository (if you own it)

### "Remote already exists" error

You already added a remote. Check with:
```bash
git remote -v
```

Remove it and re-add:
```bash
git remote remove origin
git remote add origin https://github.com/YOUR_USERNAME/image-validation-tool.git
```

## Next Steps

After pushing to GitHub:

1. ✅ Update README.md with actual repository URL (replace `YOUR_USERNAME`)
2. ✅ Add a LICENSE file if making it public
3. ✅ Set up branch protection rules (Settings → Branches)
4. ✅ Add topics/tags for discoverability
5. ✅ Create a release/tag for v2.0

---

**Need help?** Contact your team lead or DevOps team.
