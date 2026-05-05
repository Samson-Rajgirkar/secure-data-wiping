from datetime import datetime
from pathlib import Path

from fpdf import FPDF


def create_certificate(output_path: Path, certificate_id: str, file_name: str, file_size: int, sha256_hash: str):
    """Generate a secure deletion certificate PDF (no QR code)."""
    
    pdf = FPDF(orientation='L')  # Landscape orientation
    pdf.add_page()
    
    # Set background gradient
    pdf.set_fill_color(10, 22, 40)  # Dark blue background
    pdf.rect(0, 0, 297, 210, 'F')
    
    # Add glassy header bar
    pdf.set_fill_color(6, 182, 212)  # Cyan color
    pdf.rect(0, 0, 297, 40, 'F')
    
    # Title
    pdf.set_font("Helvetica", "B", 24)
    pdf.set_text_color(255, 255, 255)
    pdf.set_xy(10, 10)
    pdf.cell(0, 12, "Secure Wipe Certificate", ln=True)
    
    # Keep original certificate text flow and spacing; details start below header
    pdf.set_text_color(229, 231, 235)  # Light gray
    pdf.set_font("Helvetica", "", 11)
    pdf.ln(25)

    certificate_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")

    # Certificate details with glassy styling
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(6, 182, 212)  # Cyan for labels

    details = [
        ("File Name", file_name),
        ("File Size", f"{file_size:,} bytes"),
        ("SHA-256 Hash", sha256_hash),
        ("Method", "3-Pass Overwrite + Secure Deletion"),
        ("Completed At", certificate_time),
        ("Status", "File Permanently Erased"),
        ("Certificate ID", certificate_id),
    ]

    for label, value in details:
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(6, 182, 212)
        pdf.cell(50, 8, label + ":")

        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(229, 231, 235)
        pdf.cell(0, 8, str(value), ln=True)
    
    # Add verification seal at bottom
    pdf.set_xy(10, 160)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(6, 182, 212)
    pdf.cell(0, 8, "VERIFICATION SEAL", ln=True, align="C")
    
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(179, 179, 179)
    pdf.set_x(10)
    pdf.multi_cell(
        0,
        4,
        "This certificate confirms that the above file has been securely erased using a "
        "3-pass overwrite method with cryptographically secure random data, followed by "
        "permanent file deletion from the filesystem. Recovery is cryptographically impossible.",
        align="C"
    )
    
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(6, 182, 212)
    pdf.cell(0, 6, f"Certificate #{certificate_id[:8].upper()}", align="C")
    
    pdf.output(output_path)
    
