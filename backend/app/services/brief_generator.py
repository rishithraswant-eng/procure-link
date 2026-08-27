import os
import io
import logging
from typing import Dict, Any
from app.schemas.contract import PVCFormulaSchema, FairnessBreakdownSchema

logger = logging.getLogger("procurelink.brief_generator")

def generate_brief_html(contract_data: Dict[str, Any], pvc: PVCFormulaSchema, breakdown: FairnessBreakdownSchema, total_score: float) -> str:
    """Renders HTML template for the negotiation brief."""
    buyer_name = contract_data.get("buyer_company_name", "Buyer Entity")
    ref_num = contract_data.get("contract_ref_number", "CON-2026-001")
    
    redlines_html = ""
    for field_name in ["index_specificity", "adjustment_frequency", "notice_period", "cap_structure", "dispute_resolution"]:
        dim = getattr(breakdown, field_name)
        if dim.score <= 3 and dim.redline_text:
            title = field_name.replace("_", " ").title()
            redlines_html += f"""
            <div style="background: #FFF5F5; border-left: 4px solid #E53E3E; padding: 12px; margin-bottom: 12px; border-radius: 4px;">
                <strong style="color: #9B2C2C;">{title} (Score: {dim.score}/5):</strong>
                <p style="margin: 4px 0; color: #4A5568; font-size: 13px;">{dim.explanation}</p>
                <div style="background: #FFFFFF; padding: 8px; border: 1px dashed #FEB2B2; margin-top: 6px; font-family: monospace; font-size: 12px; color: #2D3748;">
                    <strong>Proposed Redline:</strong> "{dim.redline_text}"
                </div>
            </div>
            """

    risk_badge = "HIGH RISK" if total_score < 10 else "MODERATE RISK" if total_score <= 16 else "REASONABLE PROTECTION"
    badge_color = "#E53E3E" if total_score < 10 else "#DD6B20" if total_score <= 16 else "#38A169"

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>ProcureLink Negotiation Brief</title>
        <style>
            body {{ font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; color: #2D3748; padding: 30px; line-height: 1.5; }}
            .header {{ border-bottom: 2px solid #3182CE; padding-bottom: 15px; margin-bottom: 20px; }}
            .title {{ font-size: 24px; font-weight: bold; color: #2B6CB0; margin: 0; }}
            .subtitle {{ font-size: 14px; color: #718096; margin-top: 5px; }}
            .score-card {{ background: #EDF2F7; border-radius: 8px; padding: 20px; text-align: center; margin-bottom: 25px; }}
            .score-val {{ font-size: 42px; font-weight: bold; color: #2B6CB0; }}
            .badge {{ display: inline-block; padding: 4px 12px; border-radius: 12px; color: white; font-size: 12px; font-weight: bold; background: {badge_color}; }}
            .section-title {{ font-size: 18px; font-weight: bold; color: #2D3748; margin-top: 25px; border-bottom: 1px solid #E2E8F0; padding-bottom: 5px; }}
            .grid {{ display: table; width: 100%; margin-top: 15px; }}
            .row {{ display: table-row; }}
            .cell {{ display: table-cell; padding: 8px; border-bottom: 1px solid #EDF2F7; font-size: 13px; }}
            .footer {{ margin-top: 40px; font-size: 11px; text-align: center; color: #A0AEC0; border-top: 1px solid #E2E8F0; padding-top: 10px; }}
        </style>
    </head>
    <body>
        <div class="header">
            <div class="title">ProcureLink Contract Negotiation Brief</div>
            <div class="subtitle">Autonomous Contract Intelligence for MSME Suppliers | Ref: {ref_num}</div>
        </div>

        <div class="score-card">
            <div>FAIRNESS SCORE</div>
            <div class="score-val">{total_score} <span style="font-size: 20px;">/ 25</span></div>
            <div class="badge">{risk_badge}</div>
        </div>

        <div class="section-title">Contract Metadata</div>
        <div class="grid">
            <div class="row">
                <div class="cell"><strong>Buyer Entity:</strong> {buyer_name}</div>
                <div class="cell"><strong>Commodity Index:</strong> {pvc.commodity_index or 'MCX_STEEL_HRC'}</div>
            </div>
            <div class="row">
                <div class="cell"><strong>Adjustment Frequency:</strong> {pvc.adjustment_frequency or 'MONTHLY'}</div>
                <div class="cell"><strong>Notice Period:</strong> {pvc.notice_period_days or 14} Days</div>
            </div>
        </div>

        <div class="section-title">Recommended Redlines & Counter-Offers</div>
        <div style="margin-top: 15px;">
            {redlines_html if redlines_html else '<p style="color: #38A169;">No critical redlines required. The clause terms are well-balanced.</p>'}
        </div>

        <div class="footer">
            Generated autonomously by ProcureLink Platform • CSI-VITC ORIGINS 2026 • Confidential
        </div>
    </body>
    </html>
    """
    return html_content

def generate_pdf_reportlab(html_content: str, output_path: str) -> bool:
    """Fallback PDF generator using ReportLab when WeasyPrint system C-libraries are missing."""
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        
        doc = SimpleDocTemplate(output_path, pagesize=letter)
        styles = getSampleStyleSheet()
        story = []
        
        # Simple text clean up from HTML
        import re
        clean_text = re.sub('<[^<]+?>', ' ', html_content)
        lines = [line.strip() for line in clean_text.split('\n') if line.strip()]
        
        story.append(Paragraph("ProcureLink Negotiation Brief", styles['Heading1']))
        story.append(Spacer(1, 12))
        
        for line in lines[:30]:
            story.append(Paragraph(line, styles['Normal']))
            story.append(Spacer(1, 6))
            
        doc.build(story)
        return True
    except Exception as e:
        logger.error(f"ReportLab fallback generation failed: {e}")
        return False

def generate_negotiation_brief_pdf(contract_data: Dict[str, Any], pvc: PVCFormulaSchema, breakdown: FairnessBreakdownSchema, total_score: float, output_path: str) -> str:
    """
    Generates a PDF Negotiation Brief using WeasyPrint primary engine
    with ReportLab fallback if WeasyPrint fails (e.g., missing GTK/Pango on Windows).
    """
    html_content = generate_brief_html(contract_data, pvc, breakdown, total_score)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # Try WeasyPrint primary
    try:
        from weasyprint import HTML
        HTML(string=html_content).write_pdf(output_path)
        logger.info(f"Successfully generated PDF brief via WeasyPrint at {output_path}")
        return output_path
    except Exception as wp_err:
        logger.warning(f"WeasyPrint failed ({wp_err}). Falling back to ReportLab engine...")
        
    # Fallback to ReportLab
    success = generate_pdf_reportlab(html_content, output_path)
    if success:
        logger.info(f"Generated PDF brief via ReportLab fallback at {output_path}")
    else:
        # Create HTML fallback file if both fail
        html_path = output_path.replace(".pdf", ".html")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_content)
        logger.info(f"Saved HTML negotiation brief fallback at {html_path}")
        return html_path
        
    return output_path
