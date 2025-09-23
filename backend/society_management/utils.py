from fpdf import FPDF
from django.http import HttpResponse

def generate_bill_pdf(bill):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font('Arial', 'B', 16)

    # Title
    pdf.cell(0, 10, f"{bill.get_bill_type_display()} Bill", 0, 1, 'C')
    pdf.ln(10)

    # Bill Details
    pdf.set_font('Arial', '', 12)
    pdf.cell(0, 10, f"Bill ID: {bill.id}", 0, 1)
    pdf.cell(0, 10, f"Flat: {bill.flat}", 0, 1)
    pdf.cell(0, 10, f"Billing Period: {bill.billing_period_start} to {bill.billing_period_end}", 0, 1)
    pdf.cell(0, 10, f"Due Date: {bill.due_date}", 0, 1)
    pdf.cell(0, 10, f"Status: {bill.get_status_display()}", 0, 1)
    pdf.ln(10)

    # Amount
    pdf.set_font('Arial', 'B', 14)
    pdf.cell(0, 10, f"Amount Due: Rs. {bill.amount}", 0, 1)
    pdf.ln(10)

    # Footer
    pdf.set_font('Arial', 'I', 8)
    pdf.cell(0, 10, 'This is a computer-generated bill.', 0, 0, 'C')

    # Create response
    response = HttpResponse(pdf.output(dest='S').encode('latin-1'), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="bill_{bill.id}.pdf"'
    return response
