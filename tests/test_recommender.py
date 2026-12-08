"""
Tests our AI-powered resume recommendation system.

Uses a sample candidate and job description
to check whether Gemini generates recommendations.
"""

import os

import pytest

# Imports our CandidateProfile data model.
# Allows us to create fictional candidate profiles for testing.
from resume_parser.models import CandidateProfile

# Imports our AI-powered resume recommendation function.
# This is the primary function being tested in this file.
from resume_parser.recommender import recommend_resume_improvements


# ==========================================
# TEST 1: SUCCESSFUL AI RECOMMENDATIONS
# ==========================================

# Defines a function that tests successful recommendation generation.
@pytest.mark.skipif(os.environ.get("RUN_LIVE_GEMINI_TESTS") != "1", reason="requires a live Gemini key")
def test_resume_recommendations():
    """
    Test Gemini's job-specific resume recommendations.
    """

    # Creates a fictional CandidateProfile for testing.
    sample_profile = CandidateProfile(

        # Assigns the candidate's fictional name.
        name="John Smith",

        # Assigns the candidate's fictional email address.
        email="john@example.com",

        # Assigns the candidate's fictional phone number.
        phone="123-456-7890",

        # Assigns three technical skills to the candidate.
        skills=["Python", "SQL", "Java"],

        # Assigns an empty list because no education is provided.
        education=[],

        # Assigns an empty list because no work experience is provided.
        experience=[],

        # Assigns an empty list because no projects are provided.
        projects=[],

        # Assigns an empty list because no certifications are provided.
        certifications=[]
    )

    # Creates a fictional job description using a multiline string.
    # The job contains qualifications that the candidate already has,
    # such as Python and SQL, and qualifications not demonstrated
    # in the profile, such as Docker, REST APIs, and AWS.
    # This gives Gemini information to compare and analyze.
    sample_job = """
    Junior Software Developer

    Requirements:
    - Experience with Python programming
    - Knowledge of SQL databases
    - Familiarity with REST APIs
    - Experience with Docker
    - Basic understanding of AWS
    """

    # Calls our AI recommendation function.
    # This makes a real API request to Gemini.
    # Stores the generated recommendation dictionary.
    recommendations = recommend_resume_improvements(

        # Passes the fictional candidate's structured resume information.
        sample_profile,

        # Passes the fictional job description for comparison.
        sample_job
    )

    # Verifies that Gemini's processed response is a Python dictionary.
    # isinstance() checks whether an object belongs to a specified type.
    assert isinstance(recommendations, dict)

    # Creates a list containing the four required recommendation keys.
    expected_fields = [

        # Qualifications demonstrated in the candidate's resume
        # that match the selected job.
        "matching_qualifications",

        # Job qualifications not demonstrated in the resume.
        "missing_qualifications",

        # Suggestions for improving existing resume information.
        "resume_improvements",

        # Skills and qualifications the candidate could develop.
        "skills_to_develop"
    ]

    # Iterates through every expected recommendation category.
    # The field variable represents the current dictionary key.
    for field in expected_fields:

        # Verifies that the required category exists in the dictionary.
        assert field in recommendations

        # Verifies that the category contains a list of recommendations.
        assert isinstance(recommendations[field], list)

        # Iterates through every recommendation in the current category.
        for item in recommendations[field]:

            # Verifies that each individual recommendation is a string.
            # Prevents unexpected data types from passing the test.
            assert isinstance(item, str)

    # Prints a heading for the generated AI recommendations.
    # \n inserts a newline before the heading.
    print("\n=== AI RESUME RECOMMENDATIONS ===")

    # Iterates through every key-value pair in the recommendation dictionary.
    # items() returns the dictionary's keys and their associated values.
    # category represents the recommendation category name.
    # items represents the list of recommendations within that category.
    for category, items in recommendations.items():

        # replace('_', ' ') replaces underscores with spaces.
        # title() capitalizes the beginning of each word.
        # For example, matching_qualifications becomes
        # Matching Qualifications.
        # The f-string inserts the formatted category into the output.
        print(f"\n{category.replace('_', ' ').title()}:")

        # Iterates through every recommendation in the current category.
        for item in items:

            # Displays each recommendation as an indented bullet point.
            print(f"  - {item}")

    # Displays a success message if all preceding assertions pass.
    print("\nAI recommendation test passed!")


# Calls the successful recommendation test.
# This executes the test immediately when Python reaches this line.


# ==========================================
# TEST 2: INVALID AI RECOMMENDATION RESPONSES
# ==========================================

# Imports patch from Python's unittest.mock library.
# Allows us to temporarily replace real objects with mock objects.
from unittest.mock import patch

# Imports SimpleNamespace from Python's types module.
# Allows us to create a lightweight object that imitates
# Gemini's response object.
from types import SimpleNamespace


# Defines a function that tests invalid Gemini responses.
def test_invalid_recommendations():
    """
    Tests whether our recommender correctly
    rejects invalid responses from Gemini.
    """

    # Creates a fictional CandidateProfile for validation testing.
    sample_profile = CandidateProfile(

        # Assigns the candidate's fictional name.
        name="John Smith",

        # Assigns the candidate's fictional email address.
        email="john@example.com",

        # Assigns the candidate's fictional phone number.
        phone="123-456-7890",

        # Assigns two technical skills to the candidate.
        skills=["Python", "SQL"],

        # Assigns an empty education list.
        education=[],

        # Assigns an empty work experience list.
        experience=[],

        # Assigns an empty projects list.
        projects=[],

        # Assigns an empty certifications list.
        certifications=[]
    )

    # Creates a simple fictional job description.
    # Provides valid input so the test focuses on invalid AI responses.
    sample_job = "Python Developer requiring Python and SQL."

    # Creates a list containing four intentionally invalid responses.
    # Each response tests a different part of our validation system.
    invalid_responses = [

        # INVALID RESPONSE 1:
        # Provides ordinary text instead of valid JSON.
        # Tests whether json.loads() errors are handled correctly.
        "This is not valid JSON",

        # INVALID RESPONSE 2:
        # Provides valid JSON but only one required category.
        # Tests whether missing recommendation categories are rejected.
        '{"matching_qualifications": []}',

        # INVALID RESPONSE 3:
        # Provides all required categories, but matching_qualifications
        # contains a string instead of a list.
        # Tests whether incorrect category data types are rejected.
        # Adjacent string literals are automatically joined by Python.
        '{"matching_qualifications": "Python", '
        '"missing_qualifications": [], '
        '"resume_improvements": [], '
        '"skills_to_develop": []}',

        # INVALID RESPONSE 4:
        # Provides all required categories as lists.
        # However, matching_qualifications contains an integer.
        # Tests whether individual recommendations must be strings.
        '{"matching_qualifications": [123], '
        '"missing_qualifications": [], '
        '"resume_improvements": [], '
        '"skills_to_develop": []}'
    ]

    # Iterates through all four invalid response scenarios.
    # Each iteration tests one invalid response independently.
    for invalid_response in invalid_responses:

        # Temporarily replaces the Gemini client used in recommender.py.
        # Stores the mocked client in the mock_client variable.
        # Prevents the test from making real Gemini API requests.
        # The with statement restores the original client afterward.
        with patch("resume_parser.recommender.genai.Client") as mock_client:

            # Configures the mocked generate_content() method.
            # return_value specifies the response returned by the mock.
            mock_client.return_value.models.generate_content.return_value = (

                # Creates a fake Gemini response object.
                # The text attribute contains the current invalid response.
                # This imitates the response structure used by Gemini.
                SimpleNamespace(text=invalid_response)
            )

            # Begins a try block to test whether invalid data is rejected.
            try:

                # Calls our real recommendation function.
                # The function receives the mocked Gemini response
                # instead of contacting Google's API.
                recommend_resume_improvements(

                    # Passes the fictional candidate profile.
                    sample_profile,

                    # Passes the fictional job description.
                    sample_job
                )

            # Catches the expected ValueError raised by our recommender.
            # This indicates that the invalid response was rejected.
            except ValueError:

                # Displays a success message for the current scenario.
                print("Invalid AI response correctly rejected!")

            # Executes if the try block completes without an exception.
            else:

                # Manually raises an AssertionError because the recommender
                # incorrectly accepted an invalid AI response.
                raise AssertionError(
                    "Invalid AI response was accepted!"
                )

    # Displays a success message after all four invalid responses
    # have been tested and correctly rejected.
    print("\nAll invalid recommendation tests passed!")


# Calls the invalid recommendation response test.
test_invalid_recommendations()


# ==========================================
# TEST 3: GEMINI API FAILURE HANDLING
# ==========================================

# Imports Google's Gemini API error classes.
# Allows us to create a simulated API failure.
from google.genai import errors


# Defines a function that tests Gemini API error handling.
def test_gemini_api_failure():
    """
    Tests whether our recommender handles
    Gemini API failures correctly.
    """

    # Creates a fictional CandidateProfile for testing API failures.
    sample_profile = CandidateProfile(

        # Assigns the candidate's fictional name.
        name="John Smith",

        # Assigns the candidate's fictional email address.
        email="john@example.com",

        # Assigns the candidate's fictional phone number.
        phone="123-456-7890",

        # Assigns two technical skills to the candidate.
        skills=["Python", "SQL"],

        # Assigns an empty education list.
        education=[],

        # Assigns an empty work experience list.
        experience=[],

        # Assigns an empty projects list.
        projects=[],

        # Assigns an empty certifications list.
        certifications=[]
    )

    # Creates a valid fictional job description.
    # Ensures that input validation does not interfere with
    # the API failure scenario being tested.
    sample_job = "Python Developer requiring Python and SQL."

    # Creates a simulated Gemini API error.
    # Uses the SDK's ClientError class from the existing test.
    fake_error = errors.ClientError(

        # HTTP 503 means Service Unavailable.
        # Simulates the external AI service being unavailable.
        503,

        # Provides a dictionary containing the simulated error message.
        {"error": {"message": "Service unavailable"}}
    )

    # Temporarily replaces the Gemini client with a mock client.
    # Prevents the test from contacting the real Gemini API.
    with patch("resume_parser.recommender.genai.Client") as mock_client:

        # Configures the mocked generate_content() method to raise an error.
        # side_effect allows us to simulate an exception instead
        # of returning a successful response.
        mock_client.return_value.models.generate_content.side_effect = (

            # Specifies the simulated API error that will be raised.
            fake_error
        )

        # Begins a try block to test our recommender's error handling.
        try:

            # Calls the real recommendation function.
            # The mocked Gemini client raises the simulated API error.
            recommend_resume_improvements(

                # Passes the fictional candidate profile.
                sample_profile,

                # Passes the fictional job description.
                sample_job
            )

        # Catches the RuntimeError that our recommender should raise
        # after handling the simulated Gemini API failure.
        except RuntimeError as error:

            # Converts the exception into a string using str().
            # The in operator checks whether the expected message
            # appears anywhere inside the returned error message.
            # Verifies that the user-friendly error message was generated.
            assert (
                "AI resume recommendations are temporarily unavailable"
                in str(error)
            )

            # Displays a success message if the API error was handled.
            print("Gemini API failure handled correctly!")

        # Executes if no exception was raised by the recommender.
        else:

            # Fails the test because the expected RuntimeError
            # was not raised after the simulated API failure.
            raise AssertionError(
                "Gemini API failure was not handled!"
            )


# Calls the Gemini API failure test.
test_gemini_api_failure()