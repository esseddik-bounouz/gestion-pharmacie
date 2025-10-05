import csv
import pandas as pd
from datetime import datetime
import os
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

def export_ventes_csv(ventes_data, filename=None):
    """
    Export sales data to CSV file
    ventes_data: list of dictionaries containing sale information
    """
    if not filename:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"ventes_export_{timestamp}.csv"
    
    if not ventes_data:
        return False
    
    # Get all possible fieldnames from the data
    fieldnames = set()
    for vente in ventes_data:
        fieldnames.update(vente.keys())
    fieldnames = sorted(fieldnames)
    
    try:
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(ventes_data)
        return True
    except Exception as e:
        print(f"Error exporting to CSV: {e}")
        return False

def export_stock_excel(stock_data, filename=None, sheet_name="Stock"):
    """
    Export stock data to Excel file
    stock_data: list of dictionaries or pandas DataFrame
    """
    if not filename:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"stock_export_{timestamp}.xlsx"
    
    try:
        # Convert to DataFrame if it's a list of dictionaries
        if isinstance(stock_data, list):
            df = pd.DataFrame(stock_data)
        else:
            df = stock_data
        
        df.to_excel(filename, sheet_name=sheet_name, index=False)
        return True
    except Exception as e:
        print(f"Error exporting to Excel: {e}")
        return False

def generate_vente_pdf(vente_data, filename=None):
    """
    Generate a PDF receipt for a sale
    vente_data: dictionary containing sale information
    """
    if not filename:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"facture_{vente_data.get('numero_vente', '')}_{timestamp}.pdf"
    
    try:
        # Create PDF document
        doc = SimpleDocTemplate(filename, pagesize=letter)
        styles = getSampleStyleSheet()
        story = []
        
        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=30,
            alignment=1  # center
        )
        story.append(Paragraph("FACTURE / RECU", title_style))
        
        # Sale information
        info_data = [
            ["Numéro de vente:", vente_data.get('numero_vente', 'N/A')],
            ["Date:", vente_data.get('date_vente', 'N/A')],
            ["Client:", vente_data.get('client_nom', 'N/A')],
            ["Email:", vente_data.get('client_email', 'N/A')],
            ["Téléphone:", vente_data.get('client_telephone', 'N/A')]
        ]
        
        info_table = Table(info_data, colWidths=[150, 250])
        info_table.setStyle(TableStyle([
            ('FONT', (0, 0), (-1, -1), 'Helvetica', 10),
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
        ]))
        
        story.append(info_table)
        story.append(Spacer(1, 20))
        
        # Products table
        produits = vente_data.get('produits', [])
        if produits:
            product_data = [['Produit', 'Quantité', 'Prix unitaire', 'Total']]
            for produit in produits:
                product_data.append([
                    produit.get('nom', ''),
                    str(produit.get('quantite', 0)),
                    f"{produit.get('prix_unitaire', 0):.2f} €",
                    f"{produit.get('total', 0):.2f} €"
                ])
            
            # Add total row
            total_vente = vente_data.get('total_vente', 0)
            product_data.append(['', '', 'TOTAL:', f"{total_vente:.2f} €"])
            
            product_table = Table(product_data, colWidths=[200, 80, 100, 100])
            product_table.setStyle(TableStyle([
                ('FONT', (0, 0), (-1, -1), 'Helvetica', 10),
                ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
                ('BACKGROUND', (0, -1), (-2, -1), colors.lightgrey),
                ('FONT', (0, -1), (-1, -1), 'Helvetica-Bold', 11),
                ('LINEABOVE', (0, -1), (-1, -1), 1, colors.black),
            ]))
            
            story.append(product_table)
        
        # Build PDF
        doc.build(story)
        return True
        
    except Exception as e:
        print(f"Error generating PDF: {e}")
        return False

# Additional export functions
def export_to_json(data, filename):
    """Export data to JSON file"""
    import json
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"Error exporting to JSON: {e}")
        return False