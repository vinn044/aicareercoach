# Imports PyMuPDF using its fitz module.
# This library allows Python to open, read, and extract text from PDF files.
import fitz


# Defines a function that accepts the file path of a PDF resume.
def extract_text_from_pdf(file_path):
    """
    Extracts all readable text from a PDF resume.

    Parameters:
        file_path: The location of the PDF file being uploaded.

    Returns:
        A string containing all text extracted from the PDF.
    """

    # Opens the PDF file located at the provided file path.
    # Stores the opened PDF document in the variable called document.
    document = fitz.open(file_path)

    # Initializes an empty string that will store all extracted text.
    text = ""

    # Iterates through every page in the PDF document.
    # The page variable represents the current page being processed.
    for page in document:

        # The get_text() method extracts readable text from the current page.
        # The += operator appends the extracted text to the existing string.
        # This allows text from multiple pages to be combined into one string.
        text += page.get_text()

    # Closes the PDF document after all pages have been processed.
    # This releases the system resources used to keep the PDF open.
    document.close()

    # Returns the complete string containing the extracted resume text.
    # This text can then be passed to the rule-based or Gemini AI parser
    # to identify skills, education, experience, and other information.
    return text