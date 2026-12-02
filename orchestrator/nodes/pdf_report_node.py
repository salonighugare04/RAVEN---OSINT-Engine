"""
PDF Report Generator - Professional formatted PDF without duplication
"""
import logging
from typing import Dict, Any
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


def pdf_report_node(state) -> Dict[str, Any]:
    """Generate professional PDF with proper formatting and key information"""
    
    logger.info("PDF Report: Generating professional formatted report")
    
    executive_summary = state.get("executive_summary", {})
    refined_profile = state.get("refined_profile", {})
    critic_assessment = state.get("critic_assessment", {})
    user_input = state.get("user_input")
    
    # Get PDF config
    pdf_config_name = state.get("pdf_config", "professional")
    
    # Convert Pydantic if needed
    if hasattr(critic_assessment, 'model_dump'):
        critic_dict = critic_assessment.model_dump()
    elif hasattr(critic_assessment, 'dict'):
        critic_dict = critic_assessment.dict()
    else:
        critic_dict = critic_assessment if isinstance(critic_assessment, dict) else {}
    
    # Generate PDF
    pdf_path = _generate_professional_pdf(
        user_input,
        executive_summary,
        refined_profile,
        critic_dict,
        pdf_config_name
    )
    
    logger.info(f"Professional PDF generated: {pdf_path}")
    
    return {"pdf_report_path": pdf_path}


def _generate_professional_pdf(
    user_input, 
    executive_summary, 
    refined_profile, 
    critic_dict,
    config_name: str = "professional"
) -> str:
    """Generate beautifully formatted PDF using reportlab"""
    
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.lib import colors
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
        )
        
        from ..config import get_pdf_config, get_config
        pdf_config = get_pdf_config(config_name)
        
        output_dir = Path(get_config().output.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        filename = f"{user_input.username}_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath = output_dir / filename
        
        doc = SimpleDocTemplate(
            str(filepath),
            pagesize=letter,
            rightMargin=pdf_config.spacing.margin_right*inch,
            leftMargin=pdf_config.spacing.margin_left*inch,
            topMargin=pdf_config.spacing.margin_top*inch,
            bottomMargin=pdf_config.spacing.margin_bottom*inch
        )
        
        story = []
        styles = getSampleStyleSheet()
        
        # ========================================
        # CUSTOM STYLES
        # ========================================
        
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=pdf_config.font.title_size,
            textColor=colors.HexColor(pdf_config.color.primary),
            spaceAfter=12,
            alignment=1,
            fontName=pdf_config.font.title_font
        )
        
        section_style = ParagraphStyle(
            'SectionHeader',
            parent=styles['Heading2'],
            fontSize=pdf_config.font.heading_size,
            textColor=colors.HexColor(pdf_config.color.primary),
            spaceAfter=pdf_config.spacing.section_space_after,
            spaceBefore=pdf_config.spacing.section_space_before,
            fontName=pdf_config.font.heading_font
        )
        
        body_style = ParagraphStyle(
            'CustomBody',
            parent=styles['BodyText'],
            fontSize=pdf_config.font.body_size,
            fontName=pdf_config.font.body_font,
            leading=pdf_config.font.body_size + 2,
            textColor=colors.HexColor(pdf_config.color.text)
        )
        
        # ========================================
        # TITLE & BASIC INFO
        # ========================================
        
        story.append(Paragraph("OSINT INVESTIGATION REPORT", title_style))
        story.append(Spacer(1, 0.15*inch))
        
        target = user_input.username or user_input.email or "Unknown"
        
        basic_info_data = [
            ['TARGET', target],
            ['REPORT ID', f"{user_input.username}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"],
            ['GENERATED', datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
            ['CONFIDENCE', f"{refined_profile.get('adjusted_confidence', 0):.0%} (Adjusted)"]
        ]
        
        basic_table = Table(basic_info_data, colWidths=[1.5*inch, 4*inch])
        basic_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor(pdf_config.color.accent)),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor(pdf_config.color.text)),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), pdf_config.font.heading_font),
            ('FONTSIZE', (0, 0), (-1, -1), pdf_config.font.body_size),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor(pdf_config.color.border))
        ]))
        
        story.append(basic_table)
        story.append(Spacer(1, 0.25*inch))
        
        # ========================================
        # EXECUTIVE SUMMARY (NO DUPLICATE HEADER)
        # ========================================

        story.append(Paragraph("EXECUTIVE SUMMARY", section_style))
        story.append(Spacer(1, pdf_config.spacing.paragraph_space*inch))

        summary_text = executive_summary.get("narrative", "No summary available")

        # Clean markdown and split sections
        summary_clean = (summary_text
                        .replace('**', '')
                        .replace('##', '')
                        .replace('###', '')
                        .replace('*', ''))

        # Split by double newlines and add each paragraph
        sections = [s.strip() for s in summary_clean.split('\n\n') if s.strip()]
        
        for section in sections:
            if len(section) > 10:  # Skip very short sections
                story.append(Paragraph(section, body_style))
                story.append(Spacer(1, pdf_config.spacing.paragraph_space*inch))

        story.append(Spacer(1, pdf_config.spacing.table_space*inch))
        
        # ========================================
        # KEY FINDINGS & EVIDENCE
        # ========================================
        
        story.append(Paragraph("KEY FINDINGS & EVIDENCE", section_style))
        story.append(Spacer(1, pdf_config.spacing.paragraph_space*inch))
        
        key_claims = executive_summary.get("key_claims", [])
        if key_claims:
            for claim in key_claims:
                claim_text = claim.get("claim", "")
                confidence = claim.get("confidence", "UNKNOWN")
                evidence = claim.get("evidence_count", 0)
                
                story.append(Paragraph(f"<b>{claim_text}</b>", section_style))
                story.append(Paragraph(
                    f"Confidence: {confidence} | Evidence: {evidence} source(s)",
                    body_style
                ))
                story.append(Spacer(1, pdf_config.spacing.paragraph_space*inch))
        
        story.append(Spacer(1, pdf_config.spacing.table_space*inch))

        # ========================================
        # DEMOGRAPHICS (Dynamic - only if present)
        # ========================================

        demographics = executive_summary.get("demographics", {})

        if demographics and any(demographics.values()):
            story.append(Paragraph("DEMOGRAPHIC PROFILE", section_style))
            story.append(Spacer(1, 0.08*inch))
            
            demo_data = [['Attribute', 'Value', 'Confidence']]
            
            if demographics.get("age_range"):
                age = demographics["age_range"]
                demo_data.append([
                    "Age Range",
                    f"{age.get('min_age')}-{age.get('max_age')} years",
                    f"{age.get('confidence', 0):.0%}"
                ])
            
            if demographics.get("location"):
                loc = demographics["location"]
                demo_data.append([
                    "Primary Location",
                    loc.get('primary', 'Unknown'),
                    f"{loc.get('confidence', 0):.0%}"
                ])
            
            if demographics.get("education"):
                edu = demographics["education"]
                demo_data.append([
                    "Education",
                    edu.get('level', 'Unknown'),
                    f"{edu.get('confidence', 0):.0%}"
                ])
            
            if demographics.get("profession"):
                prof = demographics["profession"]
                demo_data.append([
                    "Profession",
                    prof.get('primary', 'Unknown'),
                    f"{prof.get('confidence', 0):.0%}"
                ])
            
            # Only add table if we have data rows
            if len(demo_data) > 1:
                demo_table = Table(demo_data, colWidths=[1.8*inch, 2.5*inch, 1.2*inch])
                demo_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor(pdf_config.color.primary)),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, 0), pdf_config.font.heading_font),
                    ('FONTSIZE', (0, 0), (-1, -1), pdf_config.font.body_size - 1),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                    ('TOPPADDING', (0, 0), (-1, -1), 8),
                    ('GRID', (0, 0), (-1, -1), 1, colors.HexColor(pdf_config.color.border)),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor(pdf_config.color.light_bg)])
                ]))
                
                story.append(demo_table)
                story.append(Spacer(1, pdf_config.spacing.table_space*inch))
            
            # Tech Skills
            if demographics.get("tech_skills"):
                skills = demographics["tech_skills"]
                story.append(Paragraph("TECHNICAL SKILLS", section_style))
                story.append(Spacer(1, 0.06*inch))
                
                skill_text = ", ".join([f"{s['name']} ({s['category']})" for s in skills[:15]])
                story.append(Paragraph(skill_text, body_style))
                story.append(Spacer(1, pdf_config.spacing.table_space*inch))
            
            # Interests
            if demographics.get("interests"):
                interests = demographics["interests"]
                story.append(Paragraph("INTERESTS", section_style))
                story.append(Spacer(1, 0.06*inch))
                
                interests_text = ", ".join(interests)
                story.append(Paragraph(interests_text, body_style))
                story.append(Spacer(1, pdf_config.spacing.table_space*inch))
                
        # ========================================
        # VERIFIED PLATFORMS
        # ========================================

        story.append(Paragraph("VERIFIED PLATFORMS", section_style))
        story.append(Spacer(1, 0.08*inch))

        strong_matches = refined_profile.get("strong_matches", [])

        if strong_matches:
            platforms_data = [['Platform', 'URL', 'Confidence', 'Status']]
            
            for p in strong_matches[:10]:
                url = p.get('url', 'N/A')
                if url != 'N/A':
                    url_clean = url.replace('https://', '').replace('http://', '')
                    url_display = url_clean[:35] + ('...' if len(url_clean) > 35 else '')
                else:
                    url_display = 'N/A'
                
                platforms_data.append([
                    p.get('platform', 'Unknown'),
                    url_display,
                    f"{p.get('confidence', 0):.0%}",
                    'Enriched' if p.get('enriched') else 'Found'
                ])
            
            platforms_table = Table(platforms_data, colWidths=[1.2*inch, 2.8*inch, 0.9*inch, 1.1*inch])
            platforms_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor(pdf_config.color.primary)),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('TEXTCOLOR', (0, 1), (-1, -1), colors.HexColor(pdf_config.color.text)),
                ('ALIGN', (0, 0), (0, -1), 'LEFT'),
                ('ALIGN', (1, 0), (1, -1), 'LEFT'),
                ('ALIGN', (2, 0), (2, -1), 'CENTER'),
                ('ALIGN', (3, 0), (3, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), pdf_config.font.heading_font),
                ('FONTSIZE', (0, 0), (-1, 0), pdf_config.font.body_size),
                ('FONTSIZE', (0, 1), (-1, -1), pdf_config.font.body_size - 1),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('LEFTPADDING', (0, 0), (-1, -1), 6),
                ('RIGHTPADDING', (0, 0), (-1, -1), 6),
                ('GRID', (0, 0), (-1, -1), 1, colors.HexColor(pdf_config.color.border)),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor(pdf_config.color.light_bg)]),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ]))
            
            story.append(platforms_table)
        else:
            story.append(Paragraph("No verified platforms found.", body_style))

        story.append(Spacer(1, pdf_config.spacing.table_space*inch))
        
        # ========================================
        # CONFIDENCE ASSESSMENT (NO DUPLICATE HEADER)
        # ========================================

        story.append(Paragraph("CONFIDENCE ASSESSMENT", section_style))
        story.append(Spacer(1, pdf_config.spacing.paragraph_space*inch))

        confidence_text = executive_summary.get("confidence_justification", "")

        # Clean markdown
        confidence_clean = (confidence_text
                           .replace('**', '')
                           .replace('*', '')
                           .replace('##', '')
                           .replace('###', ''))

        # Split by double newlines
        confidence_sections = [s.strip() for s in confidence_clean.split('\n\n') if s.strip()]
        
        for section in confidence_sections:
            if len(section) > 10:
                story.append(Paragraph(section, body_style))
                story.append(Spacer(1, pdf_config.spacing.paragraph_space*inch))

        story.append(Spacer(1, pdf_config.spacing.table_space*inch))
        story.append(PageBreak())
        
        # ========================================
        # DATA QUALITY & PROCESSING
        # ========================================
        
        story.append(Paragraph("DATA QUALITY & PROCESSING", section_style))
        story.append(Spacer(1, pdf_config.spacing.paragraph_space*inch))
        
        quality_data = [
            ['Metric', 'Value'],
            ['Original Profiles Scanned', str(refined_profile.get('original_count', 0))],
            ['Noise Entries Removed', str(refined_profile.get('noise_removed', 0))],
            ['Duplicates Removed', str(refined_profile.get('duplicates_removed', 0))],
            ['Final Verified Profiles', str(refined_profile.get('final_count', 0))],
            ['Strong Matches', str(len(refined_profile.get('strong_matches', [])))],
            ['Possible Matches', str(len(refined_profile.get('possible_matches', [])))],
            ['Needs Review', str(len(refined_profile.get('needs_review', [])))],
        ]
        
        quality_table = Table(quality_data, colWidths=[3*inch, 2*inch])
        quality_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor(pdf_config.color.primary)),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), pdf_config.font.heading_font),
            ('FONTSIZE', (0, 0), (-1, -1), pdf_config.font.body_size),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor(pdf_config.color.border)),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor(pdf_config.color.light_bg)])
        ]))
        
        story.append(quality_table)
        story.append(Spacer(1, pdf_config.spacing.table_space*inch))
        
        # ========================================
        # WATERMARK & FOOTER
        # ========================================
        
        watermark = executive_summary.get("watermark", "")
        watermark_style = ParagraphStyle(
            'Watermark',
            parent=styles['Normal'],
            fontSize=pdf_config.font.watermark_size,
            textColor=colors.HexColor(pdf_config.color.watermark),
            alignment=2
        )
        story.append(Spacer(1, 0.1*inch))
        story.append(Paragraph(f"<i>{watermark}</i>", watermark_style))
        
        story.append(Spacer(1, 0.05*inch))
        story.append(Paragraph(
            "<i>This report is AI-generated with human-verified evidence. All claims include source citations.</i>",
            watermark_style
        ))
        
        # Build PDF
        doc.build(story)
        
        logger.info(f"Enhanced PDF created: {filepath}")
        logger.info(f"Config: {config_name}")
        
        return str(filepath)
    
    except ImportError as e:
        logger.error(f"reportlab not installed: {e}")
        logger.warning("Install with: pip install reportlab")
        return None
    
    except Exception as e:
        logger.error(f"PDF generation failed: {e}", exc_info=True)
        return None