# Imports our PDF text extraction function.
from resume_parser.extractor import extract_text_from_pdf

# Imports our Gemini AI resume parsing function.
from resume_parser.ai_parser import parse_resume_with_ai

# Imports our resume data models.
# These are used to verify that Gemini's response is converted
# into the correct Python object types.
from resume_parser.models import CandidateProfile, Education, Experience

# Imports Python's JSON library.
# Used to convert fake response dictionaries into JSON strings.
import json


# ==========================================
# TEST 1: SUCCESSFUL AI RESUME PARSING
# ==========================================

# Extracts readable text from our sample PDF resume.
resume_text = extract_text_from_pdf("test_resume.pdf")

# Prints a heading for the extracted resume text.
print("----- RESUME TEXT -----")

# Displays the raw text extracted from the PDF.
print(resume_text)

# Prints a heading for Gemini's parsed response.
# \n inserts a newline before the heading.
print("\n----- AI RESPONSE -----")

# Sends the extracted resume text to our Gemini AI parser.
# This makes a real API request to Google.
# Stores the returned CandidateProfile in the result variable.
result = parse_resume_with_ai(resume_text)

# Displays the structured CandidateProfile object.
print(result)

# Verifies that the parser returns a CandidateProfile object.
# isinstance() checks whether an object belongs to a specified type.
assert isinstance(result, CandidateProfile)

# Verifies that the candidate's skills are stored in a list.
assert isinstance(result.skills, list)

# Iterates through every education entry.
# all() returns True if every evaluated condition is True.
# Verifies that all education entries are Education objects.
assert all(isinstance(item, Education) for item in result.education)

# Verifies that all work experience entries are Experience objects.
assert all(isinstance(item, Experience) for item in result.experience)

# Calls the to_json() method and verifies that it returns a string.
assert isinstance(result.to_json(), str)

# Displays a success message if the preceding assertions pass.
print("\nAll Gemini AI parser tests passed!")


# ==========================================
# TEST 2: EMPTY RESUME VALIDATION
# ==========================================

# Tests what happens when an empty resume is submitted.
# The parser should reject it before contacting Gemini.

# Begins a try block to test the parser's input validation.
try:

    # Attempts to parse an empty string.
    parse_resume_with_ai("")

    # Manually raises an AssertionError if the parser
    # incorrectly accepts the empty resume.
    raise AssertionError("Empty resume was not rejected!")

# Catches the expected ValueError raised by the parser.
# Stores the exception in the error variable.
except ValueError as error:

    # Converts the exception into a string using str().
    # Verifies that the parser returned the expected error message.
    assert str(error) == (
        "Resume text is empty. Please upload a valid resume."
    )

    # Displays a success message if the assertion passes.
    print("Empty resume test passed!")


# ==========================================
# TEST 3: GEMINI API ERROR HANDLING
# ==========================================

# Imports patch from Python's unittest.mock library.
# patch temporarily replaces real objects with mock objects
# during testing.
from unittest.mock import patch

# Imports Google's Gemini API error classes.
# Allows us to create a simulated API error.
from google.genai import errors


# Creates a fake Gemini API error.
# Simulates a request that exceeds the API's rate limit.
fake_error = errors.ClientError(

    # HTTP 429 means Too Many Requests.
    429,

    # Provides a dictionary representing the API error response.
    {
        "error": {

            # Specifies the simulated HTTP error code.
            "code": 429,

            # Provides a description of the simulated error.
            "message": "Rate limit exceeded",

            # Identifies the Gemini API error status.
            "status": "RESOURCE_EXHAUSTED"
        }
    }
)

# Temporarily replaces the Gemini client used inside ai_parser.py.
# The with statement restores the original client after testing.
with patch(
    "resume_parser.ai_parser.genai.Client"
) as mock_client:

    # return_value represents the mock client instance.
    # side_effect configures generate_content() to raise fake_error
    # instead of returning a normal Gemini response.
    # This prevents the test from making a real API request.
    mock_client.return_value.models.generate_content.side_effect = fake_error

    # Begins a try block to test API error handling.
    try:

        # Attempts to parse a fictional resume.
        # \n separates the candidate's name and job title.
        parse_resume_with_ai("John Smith\nPython Developer")

    # Catches the RuntimeError that our parser should raise
    # after handling the simulated Gemini API error.
    except RuntimeError as error:

        # Verifies that the original API error was converted
        # into the expected user-friendly error message.
        assert str(error) == (
            "Gemini AI request failed. Please try again later."
        )

        # Displays a success message if the error was handled correctly.
        print("Gemini API error handling test passed!")

    # Executes if the try block finishes without raising an exception.
    else:

        # Fails the test if the expected RuntimeError was not raised.
        raise AssertionError("Gemini API error was not handled!")


# ==========================================
# TEST 4: INVALID JSON RESPONSE
# ==========================================

# Imports SimpleNamespace from Python's types module.
# Allows us to create a simple object with named attributes.
# We use it to imitate Gemini's response object.
from types import SimpleNamespace

# Imports patch again.
# This is a duplicate import from the existing test script.
from unittest.mock import patch


# Creates a fake Gemini response object.
fake_response = SimpleNamespace(

    # Assigns invalid JSON text to the response's text attribute.
    # This simulates Gemini returning an incorrectly formatted response.
    text="This is not valid JSON!"
)


# Temporarily replaces the real Gemini client with a mock client.
with patch(
    "resume_parser.ai_parser.genai.Client"
) as mock_client:

    # Configures generate_content() to return the fake response.
    # No real API request is made during this test.
    mock_client.return_value.models.generate_content.return_value = fake_response

    # Begins a try block to test invalid JSON handling.
    try:

        # Attempts to parse a fictional resume.
        parse_resume_with_ai("John Smith\nPython Developer")

    # Catches the expected ValueError raised by the parser.
    except ValueError as error:

        # Verifies that invalid JSON produces the correct error message.
        assert str(error) == (
            "Gemini returned an invalid JSON response."
        )

        # Displays a success message if invalid JSON was rejected.
        print("Invalid JSON test passed!")

    # Executes if no exception was raised.
    else:

        # Fails the test if the parser accepted invalid JSON.
        raise AssertionError("Invalid JSON was not rejected!")


# ==========================================
# TEST 5: INVALID SKILLS FORMAT
# ==========================================

# Creates a fake Gemini response containing invalid skills data.
# Skills should be stored in a list, not a single string.
fake_skills_response = SimpleNamespace(

    # json.dumps() converts a Python dictionary into a JSON string.
    # This imitates the JSON-formatted text returned by Gemini.
    text=json.dumps({

        # Provides a fictional candidate name.
        "name": "John Smith",

        # Provides an empty email address.
        "email": "",

        # Provides an empty phone number.
        "phone": "",

        # Intentionally provides a string instead of a list.
        # This is the invalid field being tested.
        "skills": "Python, Java, SQL",

        # Provides an empty but valid education list.
        "education": [],

        # Provides an empty but valid experience list.
        "experience": [],

        # Provides an empty but valid projects list.
        "projects": [],

        # Provides an empty but valid certifications list.
        "certifications": []
    })
)


# Temporarily replaces the Gemini client with a mock client.
with patch(
    "resume_parser.ai_parser.genai.Client"
) as mock_client:

    # Configures Gemini's mocked response to contain invalid skills data.
    mock_client.return_value.models.generate_content.return_value = fake_skills_response

    # Begins a try block to test skills validation.
    try:

        # Attempts to parse a fictional software developer resume.
        parse_resume_with_ai("John Smith\nSoftware Developer")

    # Catches the expected validation error.
    except ValueError as error:

        # Verifies that the parser detected the incorrect skills type.
        assert str(error) == (
            "Gemini returned an invalid skills format. Expected a list."
        )

        # Displays a success message if invalid skills were rejected.
        print("Invalid skills format test passed!")

    # Executes if the parser does not raise an exception.
    else:

        # Fails the test if the invalid skills format was accepted.
        raise AssertionError("Invalid skills format was not rejected!")


# ==========================================
# TEST 6: INVALID EDUCATION DATA
# ==========================================

# Creates a fake Gemini response containing incomplete education data.
# The required graduation_date field is intentionally missing.
fake_education_response = SimpleNamespace(

    # Converts the fake response dictionary into JSON text.
    text=json.dumps({

        # Provides a fictional candidate name.
        "name": "John Smith",

        # Provides an empty email address.
        "email": "",

        # Provides an empty phone number.
        "phone": "",

        # Provides a valid list of technical skills.
        "skills": ["Python", "Java"],

        # Provides a list containing one education entry.
        "education": [
            {

                # Provides the candidate's university name.
                "school": "University of Texas",

                # Provides the candidate's degree.
                # graduation_date is intentionally omitted
                # to test required-field validation.
                "degree": "Computer Science"
            }
        ],

        # Provides an empty but valid experience list.
        "experience": [],

        # Provides an empty but valid projects list.
        "projects": [],

        # Provides an empty but valid certifications list.
        "certifications": []
    })
)


# Temporarily replaces the Gemini client with a mock client.
with patch(
    "resume_parser.ai_parser.genai.Client"
) as mock_client:

    # Configures the mocked Gemini client to return
    # the incomplete education response.
    mock_client.return_value.models.generate_content.return_value = fake_education_response

    # Begins a try block to test education validation.
    try:

        # Attempts to parse a fictional computer science student resume.
        parse_resume_with_ai("John Smith\nComputer Science Student")

    # Catches the expected ValueError.
    except ValueError as error:

        # Verifies that the parser detected the missing graduation_date.
        assert str(error) == (
            "Gemini returned an invalid education field: graduation_date"
        )

        # Displays a success message if incomplete education was rejected.
        print("Invalid education test passed!")

    # Executes if the parser accepts the incomplete education entry.
    else:

        # Fails the test because a required field was missing.
        raise AssertionError("Invalid education data was not rejected!")


# ==========================================
# TEST 7: INVALID WORK EXPERIENCE DATA
# ==========================================

# Creates a fake Gemini response containing incomplete experience data.
# The required company field is intentionally missing.
fake_experience_response = SimpleNamespace(

    # Converts the fake response dictionary into JSON text.
    text=json.dumps({

        # Provides a fictional candidate name.
        "name": "John Smith",

        # Provides an empty email address.
        "email": "",

        # Provides an empty phone number.
        "phone": "",

        # Provides a valid list of technical skills.
        "skills": ["Python", "Java"],

        # Provides an empty but valid education list.
        "education": [],

        # Provides a list containing one work experience entry.
        "experience": [
            {

                # Provides the candidate's job title.
                # The required company field is intentionally omitted.
                "job_title": "Software Developer",

                # Provides the employment starting date.
                "start_date": "2024",

                # Provides the employment ending date.
                "end_date": "2025",

                # Provides a description of the candidate's responsibilities.
                "description": "Developed software applications."
            }
        ],

        # Provides an empty but valid projects list.
        "projects": [],

        # Provides an empty but valid certifications list.
        "certifications": []
    })
)


# Temporarily replaces the Gemini client with a mock client.
with patch(
    "resume_parser.ai_parser.genai.Client"
) as mock_client:

    # Configures the mocked Gemini client to return
    # the incomplete work experience response.
    mock_client.return_value.models.generate_content.return_value = fake_experience_response

    # Begins a try block to test experience validation.
    try:

        # Attempts to parse a fictional software developer resume.
        parse_resume_with_ai("John Smith\nSoftware Developer")

    # Catches the expected validation error.
    except ValueError as error:

        # Verifies that the parser detected the missing company field.
        assert str(error) == (
            "Gemini returned an invalid experience field: company"
        )

        # Displays a success message if incomplete experience was rejected.
        print("Invalid experience test passed!")

    # Executes if no exception was raised.
    else:

        # Fails the test if incomplete experience data was accepted.
        raise AssertionError("Invalid experience data was not rejected!")


# ==========================================
# TEST 8: INVALID PROJECTS FORMAT
# ==========================================

# Creates a fake Gemini response containing invalid projects data.
# Projects should be stored in a list, not a single string.
fake_projects_response = SimpleNamespace(

    # Converts the fake response dictionary into JSON text.
    text=json.dumps({

        # Provides a fictional candidate name.
        "name": "John Smith",

        # Provides an empty email address.
        "email": "",

        # Provides an empty phone number.
        "phone": "",

        # Provides a valid list containing one technical skill.
        "skills": ["Python"],

        # Provides an empty but valid education list.
        "education": [],

        # Provides an empty but valid experience list.
        "experience": [],

        # Intentionally provides a string instead of a list.
        # This is the invalid field being tested.
        "projects": "AI Career Coach",

        # Provides an empty but valid certifications list.
        "certifications": []
    })
)

# Temporarily replaces the Gemini client with a mock client.
with patch(
    "resume_parser.ai_parser.genai.Client"
) as mock_client:

    # Configures the mocked Gemini client to return invalid projects data.
    mock_client.return_value.models.generate_content.return_value = fake_projects_response

    # Begins a try block to test projects validation.
    try:

        # Attempts to parse a fictional software developer resume.
        parse_resume_with_ai("John Smith\nSoftware Developer")

    # Catches the expected ValueError.
    except ValueError as error:

        # Verifies that the parser detected the incorrect projects type.
        assert str(error) == (
            "Gemini returned an invalid projects format. Expected a list."
        )

        # Displays a success message if invalid projects were rejected.
        print("Invalid projects test passed!")

    # Executes if no exception was raised.
    else:

        # Fails the test if the invalid projects format was accepted.
        raise AssertionError("Invalid projects data was not rejected!")


# ==========================================
# TEST 9: INVALID CERTIFICATIONS FORMAT
# ==========================================

# Creates a fake Gemini response containing invalid certifications data.
# Certifications should be stored in a list, not a single string.
fake_certifications_response = SimpleNamespace(

    # Converts the fake response dictionary into JSON text.
    text=json.dumps({

        # Provides a fictional candidate name.
        "name": "John Smith",

        # Provides an empty email address.
        "email": "",

        # Provides an empty phone number.
        "phone": "",

        # Provides a valid list containing one technical skill.
        "skills": ["Python"],

        # Provides an empty but valid education list.
        "education": [],

        # Provides an empty but valid experience list.
        "experience": [],

        # Provides an empty but valid projects list.
        "projects": [],

        # Intentionally provides a string instead of a list.
        # This is the invalid field being tested.
        "certifications": "AWS Certification"
    })
)

# Temporarily replaces the Gemini client with a mock client.
with patch(
    "resume_parser.ai_parser.genai.Client"
) as mock_client:

    # Configures the mocked Gemini client to return
    # invalid certifications data.
    mock_client.return_value.models.generate_content.return_value = fake_certifications_response

    # Begins a try block to test certifications validation.
    try:

        # Attempts to parse a fictional software developer resume.
        parse_resume_with_ai("John Smith\nSoftware Developer")

    # Catches the expected validation error.
    except ValueError as error:

        # Verifies that the parser detected the incorrect certifications type.
        assert str(error) == (
            "Gemini returned an invalid certifications format. Expected a list."
        )

        # Displays a success message if invalid certifications were rejected.
        print("Invalid certifications test passed!")

    # Executes if no exception was raised.
    else:

        # Fails the test if the invalid certifications format was accepted.
        raise AssertionError(
            "Invalid certifications data was not rejected!"
        )