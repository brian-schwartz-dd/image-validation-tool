# Image-Item Name Validation Tool

A Streamlit-based tool for validating that product images match their item names using AI vision models. This tool helps ensure data quality by automatically checking whether product photos accurately represent the items they're supposed to show.

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Understanding Results](#understanding-results)
- [Troubleshooting](#troubleshooting)
- [FAQs](#faqs)

## 🎯 Overview

This tool uses GPT-4o vision capabilities to validate whether product images match their item names. It's designed for bulk validation of product catalogs, catching issues like:

- Wrong images assigned to products (e.g., beef patties shown for "York Peppermint Patty")
- Mismatched categories (e.g., lettuce image for a meat product)
- Generic placeholder images
- Low-quality or unclear product photos

## ✨ Features

- **Batch Processing**: Process multiple CSV files simultaneously
- **Real-time Progress**: Live progress tracking showing "Processed X / Y SKUs"
- **Automated Exports**: Results automatically saved to disk
- **Detailed Diagnostics**: Full breakdown of match decisions and confidence levels
- **Human Feedback Loop**: Upload corrections to improve future validations
- **Flexible Column Detection**: Automatically detects item name and image URL columns
- **Multi-file Support**: Process up to 15 files in a single batch
- **Downloadable Results**: Export combined or individual CSV results

## 📦 Prerequisites

Before you begin, ensure you have:

1. **Python 3.8+** installed on your system
2. **GenAI Gateway API Key** (Portkey API key from DoorDash's ML Workbench)
3. **CSV files** with:
   - Item/product name column
   - Image URL column (publicly accessible URLs)

### Getting Your GenAI Gateway API Key

1. Complete the **GenAI @ DoorDash** codelab (internal training)
2. Join your team's GenAI workspace in ML Workbench
3. Navigate to Portkey settings
4. Copy your **Portkey API key**
5. If you don't have access, contact your team lead

## 🚀 Installation

### Step 1: Download the Repository

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/image-validation-tool.git
cd image-validation-tool

# OR download as ZIP and extract
# Then navigate to the extracted folder
```

### Step 2: Create a Virtual Environment (Recommended)

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
# On macOS/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

The tool requires:
- `streamlit` - Web interface
- `pandas` - Data processing
- `openai` - AI model integration
- `requests` - Image URL validation

## ⚙️ Configuration

### Default Output Directory

By default, validation results are saved to:
```
~/Desktop/Photo_Updates/7.Audits
```

To change this, set the environment variable:

```bash
# macOS/Linux
export IMAGE_VALIDATION_OUTPUT_DIR="/path/to/your/output/folder"

# Windows
set IMAGE_VALIDATION_OUTPUT_DIR="C:\path\to\your\output\folder"
```

Or change it directly in the tool's sidebar when running.

## 📖 Usage

### Starting the Tool

```bash
streamlit run image_validation_tool_v2.py
```

This will:
1. Open your default web browser
2. Navigate to `http://localhost:8501`
3. Display the Image Validation Tool interface

### Step-by-Step Workflow

#### 1. Configure Settings (Sidebar)

- **Enter your GenAI Gateway API Key** (required)
- **Set the output directory** for auto-saved results (optional)

#### 2. Upload CSV Files

- Click **"Browse files"** button
- Select one or more CSV files (Shift+Click or Cmd+Click for multiple)
- Supported columns (auto-detected):
  - Item names: `item_name`, `product_name`, `name`, etc.
  - Image URLs: `image_url`, `photo_url`, `url`, etc.

#### 3. Verify Column Mappings

- Each uploaded file gets its own tab
- Review the auto-detected column selections
- Adjust if necessary using the dropdown menus
- Preview the first 10 rows to confirm

#### 4. Run Validation

- Click **"🚀 Validate images"** button
- Watch the live progress: "Processed X / Y SKUs"
- Wait for completion (processes ~2 images per second)

#### 5. Review Results

**Scroll down** to the **"🎯 VALIDATION RESULTS"** section to see:

- **📈 Audit Diagnostics**: Summary metrics
  - Total rows processed
  - YES/NO/UNCERTAIN counts
  - Confidence level breakdown
  - Match × Confidence crosstab

- **📊 Saved Files**: Automatic disk exports
  - Individual file results
  - Combined results (if multiple files)
  - File paths on disk

- **📥 Download Button**: Browser download
  - Single file: Download individual CSV
  - Multiple files: Download combined CSV

- **📋 Results Preview**: Filterable table
  - Filter by match decision (YES/NO/UNCERTAIN/ERROR)
  - Filter by confidence (High/Medium/Low)
  - View full results inline

### Understanding the CSV Format

#### Input CSV Example

```csv
item_name,image_url
"York Peppermint Patty","https://example.com/images/peppermint.jpg"
"Organic Romaine Lettuce","https://example.com/images/lettuce.jpg"
"Ground Beef Patties 80/20","https://example.com/images/beef.jpg"
```

#### Output CSV Columns

- **item_name**: Original item name from input
- **image_url**: Original image URL from input
- **match_decision**: YES / NO / UNCERTAIN / ERROR
- **confidence**: High / Medium / Low / UNKNOWN
- **reasoning**: AI explanation of the decision

#### Output CSV Example

```csv
item_name,image_url,match_decision,confidence,reasoning
"York Peppermint Patty","https://...","YES","High","Image clearly shows York Peppermint Patty candy package"
"Organic Romaine Lettuce","https://...","NO","High","Image shows beef patties, not lettuce"
```

## 📊 Understanding Results

### Match Decisions

- **YES**: Image matches the item name
- **NO**: Image does NOT match (wrong product)
- **UNCERTAIN**: AI cannot confidently determine (blurry, ambiguous, etc.)
- **ERROR**: Technical error (bad URL, network issue, API error)

### Confidence Levels

- **High**: AI is very confident in its decision (>90% certainty)
- **Medium**: AI is moderately confident (60-90% certainty)
- **Low**: AI has low confidence (<60% certainty)
- **UNKNOWN**: Confidence not available (usually due to errors)

### Recommended Review Priority

1. **NO + High confidence**: Likely genuine mismatches - review first
2. **UNCERTAIN + any confidence**: Ambiguous cases - manual review needed
3. **YES + Low confidence**: May need human verification
4. **ERROR**: Fix technical issues and re-run

## 🔧 Troubleshooting

### Problem: "No CSV download button visible"

**Solution**: The download button is at the bottom of the page. Look for:
1. Green banner at the top: "✅ Validation results available below!"
2. Scroll down past all file tabs
3. Find the section: "🎯 VALIDATION RESULTS (DOWNLOAD & DIAGNOSTICS BELOW)"
4. Download button is in the "📊 Saved files" subsection

### Problem: "Only 1 of 15 files processed"

**Causes**:
- API authentication failures (check your API key)
- Missing/incorrectly named columns in CSVs
- Invalid image URLs
- Network connectivity issues

**Solution**:
1. Check the expandable error sections for each failed file
2. Look for error messages with 💡 hints
3. Fix the issues and re-upload

### Problem: "API Key Invalid" error

**Solution**:
1. Verify you copied the entire API key (no extra spaces)
2. Ensure you're using the **Portkey** API key, not OpenAI key
3. Check that your GenAI workspace access is active
4. Try regenerating your API key in ML Workbench

### Problem: "Column not found" error

**Solution**:
1. Open your CSV in a spreadsheet editor
2. Verify column names contain keywords like:
   - For item names: "item", "name", "product"
   - For URLs: "url", "image", "photo"
3. Manually select the correct columns in each file's tab

### Problem: Slow processing speed

**Expected**: ~2 images per second (0.5 second delay between requests)

**If slower**:
- Check your internet connection
- Verify image URLs are accessible (try opening a few in browser)
- API rate limiting may be in effect (wait and retry)

### Problem: Results disappeared after closing tab

**Explanation**: Results are stored in browser session state. When you:
- Close the browser tab → Results lost
- Refresh the page → Results lost
- Stop the Streamlit server → Results lost

**Solution**: Results are ALWAYS auto-saved to disk at:
- Individual files: `~/Desktop/Photo_Updates/7.Audits/image_validation_results_YYYYMMDD_HHMMSS_filename.csv`
- Combined file: `~/Desktop/Photo_Updates/7.Audits/image_validation_results_YYYYMMDD_HHMMSS_combined.csv`

Check this folder for your results even if the web UI cleared.

## ❓ FAQs

### Can I process private/authenticated image URLs?

**No.** The tool requires publicly accessible image URLs. If your images are behind authentication, you'll need to:
1. Generate temporary public URLs (e.g., signed S3 URLs)
2. Set up a proxy service for authenticated access
3. Download images locally and host them temporarily

### How accurate is the validation?

Accuracy depends on:
- **Image quality**: Clear, well-lit photos → higher accuracy
- **Item name clarity**: "Organic Romaine Lettuce" → better than "Lettuce"
- **Visual distinctiveness**: Unique products → easier to validate

Typical accuracy (based on internal testing):
- **High confidence YES/NO**: ~95% accurate
- **Medium confidence**: ~85% accurate
- **Low confidence / UNCERTAIN**: ~60-70% accurate - review manually

### How do I improve accuracy with human feedback?

1. Download the results CSV
2. Add a column called `human_override`
3. Fill it with `YES` or `NO` for rows where the AI was wrong
4. Upload the file using **"📤 Submit Human Feedback"** in the sidebar
5. Future runs will use these examples for better accuracy

### Can I run this on multiple computers simultaneously?

Yes, as long as each has:
- Python and dependencies installed
- Their own GenAI Gateway API key (or shared key with sufficient quota)
- Different output directories (to avoid file conflicts)

### What's the cost of using this tool?

Costs come from the GenAI Gateway (GPT-4o vision API calls):
- **~$0.01-0.02 per image** (varies by image size and API pricing)
- Check with your team's GenAI workspace for quota/budget limits
- Monitor usage in ML Workbench / Portkey dashboard

### How many images can I process at once?

**Technical limits**:
- No hard limit on file size
- Tested up to 10,000 images in a single batch
- Processing time: ~1-2 hours per 1,000 images

**Practical limits**:
- API rate limits (varies by workspace)
- Available quota/budget
- Browser memory (for very large results tables)

**Recommendation**: Start with 100-500 images to test, then scale up.

### Can I stop validation mid-process?

Yes, but:
- Click "Stop" in the Streamlit app (top-right, or Ctrl+C in terminal)
- Partially processed files are NOT saved
- You'll need to re-run the entire batch
- Consider breaking large jobs into smaller batches for better recovery

## 📝 File Structure

```
image-validation-tool/
├── README.md                          # This file (SOP/documentation)
├── requirements.txt                   # Python dependencies
├── image_validation_tool_v2.py        # Main application
└── human_feedback.csv                 # Auto-created on first feedback submission
```

## 🤝 Support

For issues, questions, or feature requests:

1. Check the [Troubleshooting](#troubleshooting) section
2. Review [FAQs](#faqs)
3. Contact your team lead or data quality team
4. Submit an issue on GitHub (internal repository)

## 📄 License

Internal tool for DoorDash use only. Not for public distribution.

---

**Version**: 2.0
**Last Updated**: 2026-04-09
**Maintained By**: Data Quality Team
