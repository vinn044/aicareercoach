# Imports our resume processing service from service.py.
# This function coordinates PDF extraction and resume parsing.
from resume_parser.service import process_resume

# Imports our CandidateProfile data model.
# Used to verify that the service returns the correct object type.
from resume_parser.models import CandidateProfile


# ==========================================
# TEST 1: COMPLETE RESUME PROCESSING PIPELINE
# ==========================================

# Defines a function that tests the complete resume processing service.
def test_resume_service():

    # Processes our existing sample PDF resume.
    # Extracts readable text and attempts to parse it using Gemini.
    # If Gemini encounters a handled error, the rule-based parser is used.
    # Stores the resulting CandidateProfile in the profile variable.
    profile = process_resume("test_resume.pdf")

    # Verifies that the returned object is a CandidateProfile.
    assert isinstance(profile, CandidateProfile)

    # Verifies that the candidate's name is stored as a string.
    assert isinstance(profile.name, str)

    # Verifies that the candidate's skills are stored in a list.
    assert isinstance(profile.skills, list)

    # Verifies that the candidate's education is stored in a list.
    assert isinstance(profile.education, list)

    # Verifies that the candidate's work experience is stored in a list.
    assert isinstance(profile.experience, list)

    # Prints a heading for the processed resume information.
    # \n inserts a newline before the heading.
    print("\n----- PROCESSED RESUME -----")

    # Converts the CandidateProfile into a JSON-formatted string
    # and displays the extracted information in the terminal.
    print(profile.to_json())

    # Displays a success message if all preceding assertions pass.
    print("\nResume service test passed!")


# Checks whether this file is being executed as the main module.
# Prevents this particular test function from automatically running
# when the file is imported as a module.
if __name__ == "__main__":

    # Calls the complete resume processing test.
    test_resume_service()


# ==========================================
# TEST 2: RESUME DICTIONARY CONVERSION
# ==========================================

# Imports patch from Python's unittest.mock library.
# Allows us to temporarily replace real functions with mock functions.
from unittest.mock import patch

# Imports the function responsible for processing a resume
# and converting the resulting profile into a dictionary.
from resume_parser.service import process_resume_to_dict

# Imports the CandidateProfile model again.
# This is a duplicate import from the existing test script.
from resume_parser.models import CandidateProfile


# Creates a fictional CandidateProfile object for testing.
# Allows us to test dictionary conversion without processing a real PDF.
fake_profile = CandidateProfile(

    # Assigns a fictional candidate name.
    name="John Smith",

    # Assigns a fictional email address.
    email="john@example.com",

    # Assigns an empty string because no phone number is provided.
    phone="",

    # Assigns a list containing three technical skills.
    skills=["Python", "Java", "SQL"],

    # Assigns an empty list because no education is provided.
    education=[],

    # Assigns an empty list because no work experience is provided.
    experience=[],

    # Assigns a list containing one project.
    projects=["AI Career Coach"],

    # Assigns an empty list because no certifications are provided.
    certifications=[]
)


# Temporarily replaces the real process_resume() function
# inside service.py with a mocked version.
# The with statement restores the original function afterward.
with patch(

    # Specifies the location of the function being replaced.
    "resume_parser.service.process_resume",

    # Configures the mocked function to return our fictional profile.
    # This prevents PDF extraction and real Gemini API requests.
    return_value=fake_profile
):

    # Calls the dictionary conversion function using a fictional filename.
    # Because process_resume() is mocked, no actual PDF is required.
    # Stores the returned dictionary in the result variable.
    result = process_resume_to_dict("fake_resume.pdf")

    # Verifies that the returned result is a Python dictionary.
    assert isinstance(result, dict)

    # Verifies that the candidate's name was correctly converted.
    assert result["name"] == "John Smith"

    # Verifies that the candidate's skills were correctly converted.
    # List equality checks both the values and their order.
    assert result["skills"] == ["Python", "Java", "SQL"]

    # Verifies that the candidate's project was correctly converted.
    assert result["projects"] == ["AI Career Coach"]

    # Displays a success message if all dictionary assertions pass.
    print("Resume dictionary service test passed!")


# ==========================================
# TEST 3: AUTOMATIC RULE-BASED FALLBACK
# ==========================================

# Imports patch again to simulate an AI parser failure.
# This is a duplicate import from the existing test script.
from unittest.mock import patch

# Imports our resume processing service again.
from resume_parser.service import process_resume

# Imports our CandidateProfile model again.
from resume_parser.models import CandidateProfile


# Defines a function that tests the automatic fallback system.
def test_gemini_fallback():
    """
    Tests whether the original rule-based parser
    takes over when Gemini AI is unavailable.
    """

    # Creates a fictional resume containing basic candidate information.
    # Adjacent string literals inside parentheses are automatically
    # combined into one string by Python.
    fake_resume_text = (

        # Provides the candidate's name followed by a newline.
        "John Smith\n"

        # Provides the candidate's email followed by a newline.
        "Email: john@example.com\n"

        # Provides the heading for the resume's skills section.
        "Skills\n"

        # Provides three technical skills separated by commas.
        "Python, Java, SQL\n"
    )

    # Temporarily replaces the PDF extraction function.
    # This allows us to simulate PDF extraction without opening a file.
    with patch(

        # Specifies the extractor function used by service.py.
        "resume_parser.service.extract_text_from_pdf",

        # Configures the mocked extractor to return our fictional resume.
        return_value=fake_resume_text
    ):

        # Creates a second mock inside the first mock.
        # Both functions remain mocked while this nested block executes.
        with patch(

            # Specifies the Gemini parsing function used by service.py.
            "resume_parser.service.parse_resume_with_ai",

            # Configures the mocked AI parser to raise a RuntimeError.
            # side_effect allows us to simulate an exception.
            # This imitates Gemini being unavailable.
            side_effect=RuntimeError("Gemini API unavailable")
        ):

            # Calls the real resume processing service.
            # The mocked extractor returns the fictional resume text.
            # The mocked AI parser raises a RuntimeError.
            # The service should catch the error and use the real
            # rule-based parser instead.
            profile = process_resume("fake_resume.pdf")

            # Verifies that the fallback returns a CandidateProfile object.
            assert isinstance(profile, CandidateProfile)

            # Verifies that Python was extracted from the fictional resume.
            # This confirms that the returned profile contains
            # expected information after the simulated Gemini failure.
            assert "Python" in profile.skills

            # Displays a success message if the fallback assertions pass.
            print("Gemini fallback test passed!")


# Calls the fallback test function.
# This executes the test immediately when Python reaches this line.
test_gemini_fallback()


# ==========================================
# TEST 4: SUCCESSFUL GEMINI PROCESSING
# ==========================================

# Defines a function that verifies the service uses Gemini's result
# when the AI parser completes successfully.
def test_gemini_success():
    """
    Verify that Gemini's result is used when
    the AI parser works successfully.
    """

    # Creates a fictional resume containing a name and two skills.
    # \n separates the name from the skills section.
    fake_resume_text = "John Smith\nSkills: Python, Java"

    # Creates a fictional CandidateProfile representing
    # a successful response from our Gemini AI parser.
    fake_profile = CandidateProfile(

        # Assigns the candidate's name.
        name="John Smith",

        # Assigns the candidate's fictional email address.
        email="john@example.com",

        # Assigns an empty phone number.
        phone="",

        # Assigns the candidate's two technical skills.
        skills=["Python", "Java"],

        # Assigns an empty education list.
        education=[],

        # Assigns an empty work experience list.
        experience=[],

        # Assigns an empty projects list.
        projects=[],

        # Assigns an empty certifications list.
        certifications=[]
    )

    # Temporarily replaces the PDF extraction function.
    # Prevents the test from opening an actual PDF.
    with patch(

        # Specifies the extractor function used by service.py.
        "resume_parser.service.extract_text_from_pdf",

        # Configures the mocked extractor to return our fictional resume.
        return_value=fake_resume_text
    ):

        # Temporarily replaces the Gemini AI parsing function.
        # Simulates successful AI parsing without contacting Google.
        with patch(

            # Specifies the AI parsing function used by service.py.
            "resume_parser.service.parse_resume_with_ai",

            # Configures the mocked AI parser to return
            # our fictional CandidateProfile.
            return_value=fake_profile

        # Stores the mocked function in mock_ai.
        # This allows us to inspect how the function was called.
        ) as mock_ai:

            # Calls the real resume processing service.
            # The service receives the mocked extracted text
            # and the mocked successful AI response.
            profile = process_resume("fake_resume.pdf")

            # Verifies that the mocked AI parser was called exactly once.
            # Also verifies that it received the correct resume text.
            mock_ai.assert_called_once_with(fake_resume_text)

            # Verifies that the returned profile is the exact same
            # object as the fictional Gemini response.
            # The is operator compares object identity,
            # rather than comparing the contents of two objects.
            assert profile is fake_profile

            # Displays a success message if all assertions pass.
            print("Gemini success test passed!")


# Calls the successful Gemini processing test.
test_gemini_success()