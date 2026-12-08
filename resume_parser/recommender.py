"""
Job-Specific AI Resume Recommendation System.

Uses Gemini AI to compare a candidate's resume
against a selected job description and provide
personalized recommendations.
"""

# Imports Python's JSON library.
# Allows us to convert Gemini's JSON response into Python data.
import json

# Imports Google's Generative AI SDK.
# Allows our application to communicate with Gemini AI.
from google import genai

# Imports Google's API error classes.
# Allows us to handle errors returned by the Gemini API.
from google.genai import errors
from httpx import TransportError


# Defines a function that accepts a candidate's structured resume
# profile and the description of a selected job.
def recommend_resume_improvements(profile, job_description):
    """
    Generates job-specific resume recommendations.

    Parameters:
        profile: CandidateProfile object containing
                 the user's resume information.

        job_description: String containing the
                         selected job's requirements.

    Returns:
        Dictionary containing the AI recommendations.
    """

    # ------------------------------------------------------------
    # STEP 1: VALIDATE THE JOB DESCRIPTION
    # ------------------------------------------------------------

    # Checks whether the job description is a string.
    # isinstance() determines whether a value belongs to a specific type.
    # strip() removes whitespace from the beginning and end of the string.
    # The or operator allows either condition to trigger the error.
    # Short-circuit evaluation prevents strip() from being called
    # if the job description is not a string.
    if not isinstance(job_description, str) or not job_description.strip():

        # Raises a ValueError if the job description is invalid or empty.
        # Prevents unnecessary API requests to Gemini.
        raise ValueError("Job description cannot be empty.")

    # ------------------------------------------------------------
    # STEP 2: CONVERT THE CANDIDATE PROFILE INTO JSON
    # ------------------------------------------------------------

    # Calls the to_json() method defined in models.py.
    # Converts the CandidateProfile object into a JSON-formatted string.
    # This provides Gemini with structured resume information
    # instead of sending an entire Python object.
    resume_json = profile.to_json()

    # ------------------------------------------------------------
    # STEP 3: INITIALIZE THE GEMINI CLIENT
    # ------------------------------------------------------------

    # Creates a client that communicates with Google's Gemini API.
    # The client can retrieve its API key from the GEMINI_API_KEY
    # environment variable instead of hardcoding credentials.

    # ------------------------------------------------------------
    # STEP 4: CREATE THE AI PROMPT
    # ------------------------------------------------------------

    # Creates a multiline formatted string, also known as an f-string.
    # The prompt provides Gemini with instructions, rules,
    # the candidate's resume, and the selected job description.
    #
    # The first paragraph assigns Gemini the role of an AI career coach.
    #
    # The Identify section defines four categories of recommendations:
    # 1. Existing qualifications that match the job.
    # 2. Qualifications not demonstrated in the resume.
    # 3. Improvements to existing resume content.
    # 4. Qualifications the candidate could develop in the future.
    #
    # The IMPORTANT RULES section instructs Gemini to avoid
    # inventing information or recommending dishonest resume changes.
    #
    # Gemini is instructed not to calculate a match percentage
    # because our existing semantic matching system handles scoring.
    #
    # Double curly braces are used to represent literal curly braces
    # inside an f-string instead of Python expressions.
    #
    # The resume_json and job_description variables are inserted
    # directly into the prompt using f-string interpolation.
    prompt = f"""
    You are an AI career coach helping a job applicant
    improve their resume for a specific position.

    Compare the candidate's resume with the job
    description provided below.

    Identify:
    1. Skills and qualifications the candidate already has.
    2. Required skills and qualifications not demonstrated
       in the resume.
    3. Ways to improve how existing experience is described.
    4. Skills, certifications, or projects the candidate
       could develop to become more qualified.

    IMPORTANT RULES:
    - Only use information actually found in the resume.
    - Never invent qualifications or work experience.
    - Do not suggest adding skills the candidate
      has not actually learned.
    - Distinguish missing resume evidence from
      genuinely missing qualifications.
    - Make recommendations specific and actionable.
    - Do not calculate a match percentage.
      Our existing job matching system handles scoring.

    Return a JSON object with exactly these fields:

    {{
        "matching_qualifications": [],
        "missing_qualifications": [],
        "resume_improvements": [],
        "skills_to_develop": []
    }}

    Each field must contain a list of strings.

    CANDIDATE RESUME:
    {resume_json}

    JOB DESCRIPTION:
    {job_description}
    """

    # ------------------------------------------------------------
    # STEP 5: SEND THE REQUEST TO GEMINI
    # ------------------------------------------------------------

    # Begins a try block to handle potential API request failures.
    try:
        client = genai.Client(http_options={"timeout": 15000})

        # Calls Gemini's generate_content() method.
        # Stores the response returned by Gemini in the response variable.
        response = client.models.generate_content(

            # Specifies which Gemini AI model will analyze the resume.
            model="gemini-3.5-flash-lite",

            # Sends the previously constructed prompt to Gemini.
            # Includes the instructions, resume, and job description.
            contents=prompt,

            # Provides additional configuration for the API request.
            config={

                # Requests a JSON-formatted response instead of
                # ordinary conversational text.
                "response_mime_type": "application/json"
            }
        )

    # Catches API errors returned by Google's Gemini service.
    # Stores the original exception in the error variable.
    except (errors.APIError, TransportError, ValueError) as error:

        # Raises a RuntimeError with a user-friendly message.
        # Prevents raw API error details from being directly presented
        # as the application's error message.
        raise RuntimeError(
            "AI resume recommendations are temporarily "
            "unavailable. Please try again later."

        # Preserves the original exception for debugging purposes.
        ) from error

    # ------------------------------------------------------------
    # STEP 6: CONVERT THE JSON RESPONSE INTO PYTHON DATA
    # ------------------------------------------------------------

    # Begins a try block to handle potential JSON parsing errors.
    try:

        # response.text contains the text generated by Gemini.
        # json.loads() converts JSON-formatted text into Python objects.
        # Stores the converted information in recommendations.
        recommendations = json.loads(response.text)

    # Catches JSONDecodeError if the response contains invalid JSON.
    # Catches TypeError if the response has an unsupported input type.
    except (json.JSONDecodeError, TypeError):

        # Raises a ValueError indicating that Gemini's response
        # could not be converted into valid Python data.
        raise ValueError(
            "Gemini returned an invalid recommendation response."
        )

    # ------------------------------------------------------------
    # STEP 7: VALIDATE THE RESPONSE STRUCTURE
    # ------------------------------------------------------------

    # Checks whether the converted response is a Python dictionary.
    # The not operator reverses the result of isinstance().
    # This prevents lists, strings, and other unexpected structures
    # from being treated as recommendation dictionaries.
    if not isinstance(recommendations, dict):

        # Raises a ValueError if the response is not a dictionary.
        raise ValueError(
            "AI recommendations must be a dictionary."
        )

    # ------------------------------------------------------------
    # STEP 8: DEFINE THE REQUIRED RECOMMENDATION CATEGORIES
    # ------------------------------------------------------------

    # Creates a list containing the four required dictionary keys.
    # These keys represent the categories requested in our AI prompt.
    required_fields = [

        # Qualifications already demonstrated in the candidate's resume
        # that are relevant to the selected job.
        "matching_qualifications",

        # Job requirements that are not demonstrated in the resume.
        # This does not necessarily mean the candidate lacks them.
        "missing_qualifications",

        # Suggestions for improving how existing qualifications,
        # experience, and accomplishments are presented.
        "resume_improvements",

        # Skills, certifications, or projects the candidate
        # could develop to become more qualified for the position.
        "skills_to_develop"
    ]

    # ------------------------------------------------------------
    # STEP 9: VALIDATE EACH RECOMMENDATION CATEGORY
    # ------------------------------------------------------------

    # Iterates through every required recommendation category.
    # The field variable represents the current dictionary key.
    for field in required_fields:

        # Checks whether the required field is missing
        # or whether its value is not a list.
        #
        # Short-circuit evaluation prevents recommendations[field]
        # from being accessed if the field does not exist.
        #
        # This ensures every required recommendation category
        # exists and contains the expected list structure.
        if field not in recommendations or not isinstance(
            recommendations[field], list
        ):

            # Raises a ValueError identifying the invalid or missing field.
            # The f-string inserts the current field name into the message.
            raise ValueError(
                f"Invalid or missing recommendation field: {field}"
            )

        # Iterates through every recommendation in the current category.
        # The item variable represents an individual recommendation.
        for item in recommendations[field]:

            # Checks whether the current recommendation is a string.
            # Prevents numbers, dictionaries, lists, or other data types
            # from being treated as written recommendations.
            if not isinstance(item, str):

                # Raises a ValueError identifying the category
                # that contains an invalid recommendation.
                raise ValueError(
                    f"Invalid recommendation item in: {field}"
                )

    # ------------------------------------------------------------
    # STEP 10: RETURN THE VALIDATED RECOMMENDATIONS
    # ------------------------------------------------------------

    # Returns the dictionary containing Gemini's recommendations.
    # The backend can serialize this dictionary into JSON
    # and send it to the frontend for display.
    return recommendations