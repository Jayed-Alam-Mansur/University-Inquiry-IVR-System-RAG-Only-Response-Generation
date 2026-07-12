"""
Generate all charts for the KU IVR Project README.
Produces publication-quality PNG charts in the assets/ directory.
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
from pathlib import Path

ASSETS = Path("assets")
ASSETS.mkdir(exist_ok=True)

# ── Color palette ────────────────────────────────────────────────────────
COLORS = {
    'primary': '#2563EB',
    'secondary': '#7C3AED',
    'success': '#059669',
    'warning': '#D97706',
    'danger': '#DC2626',
    'info': '#0891B2',
    'slate': '#475569',
    'rose': '#E11D48',
}
PALETTE = ['#2563EB', '#7C3AED', '#059669', '#D97706', '#0891B2', '#E11D48', '#475569']

plt.rcParams.update({
    'font.family': 'sans-serif',
    'font.size': 11,
    'axes.titlesize': 14,
    'axes.titleweight': 'bold',
    'axes.labelsize': 12,
    'figure.facecolor': '#FAFBFC',
    'axes.facecolor': '#FAFBFC',
    'axes.edgecolor': '#E2E8F0',
    'axes.grid': True,
    'grid.alpha': 0.3,
    'grid.color': '#CBD5E1',
})


# ── Chart 1: Gap-Fill Filtered Blocks per Category (horizontal bar) ─────

def chart_gap_fill_blocks():
    categories = [
        'exam_schedule', 'scholarship_inquiry', 'admission_process',
        'contact_department', 'hostel_availability', 'admission_deadline',
        'general_fee_structure'
    ]
    filtered = [1481, 191, 105, 92, 89, 14, 0]
    labels = [
        'Exam Schedule', 'Scholarship Inquiry', 'Admission Process',
        'Contact Department', 'Hostel Availability', 'Admission Deadline',
        'Fee Structure (OCR)'
    ]
    
    fig, ax = plt.subplots(figsize=(10, 5.5))
    bars = ax.barh(labels[::-1], filtered[::-1], color=PALETTE[::-1], height=0.6, edgecolor='white', linewidth=0.5)
    
    for bar, val in zip(bars, filtered[::-1]):
        label = f'{val:,}' if val > 0 else 'Image OCR'
        ax.text(bar.get_width() + 15, bar.get_y() + bar.get_height()/2, label,
                va='center', fontweight='bold', fontsize=10, color='#334155')
    
    ax.set_xlabel('Filtered Text Blocks (boilerplate removed)')
    ax.set_title('Gap-Fill Scrape — Filtered Content Blocks per Category')
    ax.set_xlim(0, max(filtered) * 1.15)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    
    plt.tight_layout()
    plt.savefig(ASSETS / 'gap_fill_blocks_per_category.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("✓ gap_fill_blocks_per_category.png")


# ── Chart 2: Boilerplate Ratio per Category ──────────────────────────────

def chart_boilerplate_ratio():
    labels = [
        'Admission\nDeadline', 'Admission\nProcess', 'Hostel\nAvailability',
        'Contact\nDepartment', 'Scholarship\nInquiry', 'Exam\nSchedule'
    ]
    ratios = [75, 51, 49, 48, 47, 4]
    colors_bar = ['#DC2626', '#D97706', '#D97706', '#D97706', '#059669', '#059669']
    
    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(labels, ratios, color=colors_bar, width=0.55, edgecolor='white', linewidth=0.5)
    
    for bar, val in zip(bars, ratios):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1.5, f'{val}%',
                ha='center', fontweight='bold', fontsize=11, color='#334155')
    
    ax.set_ylabel('Boilerplate Ratio (%)')
    ax.set_title('Boilerplate Contamination by Category')
    ax.set_ylim(0, 100)
    ax.axhline(y=50, color='#DC2626', linestyle='--', alpha=0.4, label='50% threshold')
    ax.legend(loc='upper right', framealpha=0.7)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    
    plt.tight_layout()
    plt.savefig(ASSETS / 'boilerplate_ratio.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("✓ boilerplate_ratio.png")


# ── Chart 3: Exam Date Recency Distribution ──────────────────────────────

def chart_exam_recency():
    years = ['2022', '2023', '2024', '2025', '2026']
    counts = [62, 140, 172, 185, 137]
    colors_bar = ['#94A3B8', '#94A3B8', '#94A3B8', '#D97706', '#059669']
    
    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(years, counts, color=colors_bar, width=0.55, edgecolor='white', linewidth=0.5)
    
    for bar, val in zip(bars, counts):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 3, str(val),
                ha='center', fontweight='bold', fontsize=11, color='#334155')
    
    ax.set_xlabel('Year Mentioned in Exam Notice')
    ax.set_ylabel('Number of Text Blocks')
    ax.set_title('Exam Schedule — Date Recency Distribution')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    
    legend_elements = [
        mpatches.Patch(facecolor='#94A3B8', label='Stale (historical)'),
        mpatches.Patch(facecolor='#D97706', label='Recent (2025)'),
        mpatches.Patch(facecolor='#059669', label='Current (2026)'),
    ]
    ax.legend(handles=legend_elements, loc='upper left', framealpha=0.7)
    
    plt.tight_layout()
    plt.savefig(ASSETS / 'exam_date_recency.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("✓ exam_date_recency.png")


# ── Chart 4: KB Verification Status (donut) ─────────────────────────────

def chart_kb_verification():
    labels = ['Verified ✓', 'Needs Confirmation']
    sizes = [8, 2]
    colors_pie = ['#059669', '#D97706']
    explode = (0.03, 0.08)
    
    fig, ax = plt.subplots(figsize=(6, 6))
    wedges, texts, autotexts = ax.pie(
        sizes, labels=labels, colors=colors_pie, explode=explode,
        autopct='%1.0f%%', startangle=90, pctdistance=0.75,
        wedgeprops=dict(width=0.4, edgecolor='white', linewidth=2)
    )
    for t in autotexts:
        t.set_fontweight('bold')
        t.set_fontsize(14)
    for t in texts:
        t.set_fontsize(12)
    
    ax.text(0, 0, '10\nIntents', ha='center', va='center', fontsize=16, fontweight='bold', color='#334155')
    ax.set_title('Knowledge Base — Verification Status')
    
    plt.tight_layout()
    plt.savefig(ASSETS / 'kb_verification_status.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("✓ kb_verification_status.png")


# ── Chart 5: Data Pipeline Overview (combined bar) ───────────────────────

def chart_pipeline_overview():
    categories = ['Initial Scrape\n(682 URLs)', 'Gap-Fill Scrape\n(13 URLs)', 'Final KB\n(10 intents)']
    raw = [5155, 2499, 0]
    filtered = [3175, 1972, 10]
    
    x = np.arange(len(categories))
    width = 0.3
    
    fig, ax = plt.subplots(figsize=(9, 5.5))
    bars1 = ax.bar(x - width/2, raw, width, label='Raw Blocks', color='#94A3B8', edgecolor='white')
    bars2 = ax.bar(x + width/2, filtered, width, label='Filtered / Final', color='#2563EB', edgecolor='white')
    
    for bar, val in zip(bars1, raw):
        if val > 0:
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 50, f'{val:,}',
                    ha='center', fontweight='bold', fontsize=10, color='#64748B')
    for bar, val in zip(bars2, filtered):
        if val > 0:
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 50, f'{val:,}',
                    ha='center', fontweight='bold', fontsize=10, color='#1E40AF')
    
    ax.set_ylabel('Count')
    ax.set_title('Data Pipeline — Raw → Filtered → Final KB')
    ax.set_xticks(x)
    ax.set_xticklabels(categories)
    ax.legend(loc='upper right', framealpha=0.7)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    
    plt.tight_layout()
    plt.savefig(ASSETS / 'data_pipeline_overview.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("✓ data_pipeline_overview.png")


# ── Chart 6: Original scrape pages per category ─────────────────────────

def chart_pages_per_category():
    categories = ['Exam\nSchedule', 'Admission\nProcess', 'Admission\nDeadline', 'Hostel\nAvailability']
    pages = [624, 40, 9, 9]
    
    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(categories, pages, color=PALETTE[:4], width=0.55, edgecolor='white', linewidth=0.5)
    
    for bar, val in zip(bars, pages):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 8, str(val),
                ha='center', fontweight='bold', fontsize=12, color='#334155')
    
    ax.set_ylabel('Pages Scraped')
    ax.set_title('Initial Scrape — Pages per Category')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    
    plt.tight_layout()
    plt.savefig(ASSETS / 'pages_per_category.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("✓ pages_per_category.png (updated)")


# ── Chart 7: Text blocks per category (original scrape) ─────────────────

def chart_blocks_per_category():
    categories = ['Admission\nProcess', 'Exam\nSchedule', 'Hostel\nAvailability', 'Admission\nDeadline']
    blocks = [3184, 1221, 562, 188]
    
    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(categories, blocks, color=[PALETTE[1], PALETTE[0], PALETTE[3], PALETTE[2]], width=0.55, edgecolor='white', linewidth=0.5)
    
    for bar, val in zip(bars, blocks):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 30, f'{val:,}',
                ha='center', fontweight='bold', fontsize=11, color='#334155')
    
    ax.set_ylabel('Total Text Blocks')
    ax.set_title('Initial Scrape — Raw Text Blocks per Category')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    
    plt.tight_layout()
    plt.savefig(ASSETS / 'blocks_per_category.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("✓ blocks_per_category.png (updated)")


# ── Chart 8: Fee structure breakdown ─────────────────────────────────────

def chart_fee_breakdown():
    programs = ['Engineering\n(4-year)', 'Architecture\n(5-year)', "Master's\n(Engineering)"]
    fees = [960, 1097, 475]
    colors_bar = ['#2563EB', '#7C3AED', '#0891B2']
    
    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(programs, fees, color=colors_bar, width=0.45, edgecolor='white', linewidth=0.5)
    
    for bar, val in zip(bars, fees):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 12,
                f'NPR {val:,}K', ha='center', fontweight='bold', fontsize=12, color='#334155')
    
    ax.set_ylabel('Total Fee (thousands NPR)')
    ax.set_title('KU School of Engineering — Fee Structure')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.set_ylim(0, 1300)
    
    plt.tight_layout()
    plt.savefig(ASSETS / 'fee_structure_breakdown.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("✓ fee_structure_breakdown.png")


if __name__ == '__main__':
    print("Generating charts...\n")
    chart_gap_fill_blocks()
    chart_boilerplate_ratio()
    chart_exam_recency()
    chart_kb_verification()
    chart_pipeline_overview()
    chart_pages_per_category()
    chart_blocks_per_category()
    chart_fee_breakdown()
    print(f"\nAll charts saved to {ASSETS.resolve()}/")
