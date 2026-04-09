# Quick Start Guide

Get up and running in 5 minutes!

## 1. Install (One-time setup)

```bash
# Download the repository
git clone https://github.com/YOUR_USERNAME/image-validation-tool.git
cd image-validation-tool

# Install dependencies
pip install -r requirements.txt
```

## 2. Get Your API Key

1. Go to ML Workbench / Portkey
2. Copy your **Portkey API Key**
3. Keep it handy - you'll paste it in the tool

## 3. Prepare Your CSV

Your CSV needs two columns:
- **Item names**: `item_name`, `product_name`, `name`, etc.
- **Image URLs**: `image_url`, `photo_url`, `url`, etc.

See [example_input.csv](example_input.csv) for reference.

## 4. Run the Tool

```bash
streamlit run image_validation_tool_v2.py
```

## 5. Use the Interface

1. **Paste your API key** in the sidebar (left)
2. **Upload your CSV** file(s)
3. **Verify column mappings** in each tab
4. **Click "🚀 Validate images"**
5. **Wait for processing** (watch the progress bar)
6. **Scroll down** to see results
7. **Download the CSV** with validation results

## Results Location

Results are auto-saved to:
```
~/Desktop/Photo_Updates/7.Audits/
```

Files are named:
```
image_validation_results_YYYYMMDD_HHMMSS_yourfilename.csv
```

## What's in the Results?

Each row gets:
- ✅ **match_decision**: YES / NO / UNCERTAIN / ERROR
- 🎯 **confidence**: High / Medium / Low
- 📝 **reasoning**: Why the AI made that decision

## Next Steps

- Review rows where `match_decision = NO` (potential issues)
- Manually check `UNCERTAIN` cases
- Upload corrections to improve future accuracy

---

**Need help?** See the full [README.md](README.md) for detailed documentation.
