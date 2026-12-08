# Imports APIRouter to organize related API endpoints
# without defining every endpoint directly in main.py.
# Imports HTTPException to return HTTP errors to the frontend.
from fastapi import APIRouter, HTTPException

# Imports Pydantic's BaseModel class.
# BaseModel allows us to define and validate API request
# and response data using Python type annotations.
from pydantic import BaseModel

# Imports the existing resume data models from models.py.
from resume_parser.models import (

    # Represents the candidate's complete resume information.
    CandidateProfile,

    # Represents an individual educational qualification.
    Education,

    # Represents an individual work experience entry.
    Experience,
)

# Imports our AI-powered resume recommendation function.
# This function communicates with Gemini to generate
# personalized recommendations for a selected job.
from resume_parser.recommender import recommend_resume_improvements


# Creates a standalone router for AI resume recommendations.
# This router can be registered with the main FastAPI application.
router = APIRouter(

    # Adds /api/resume to the beginning of every endpoint
    # defined within this router.
    prefix="/api/resume",

    # Groups these endpoints under Resume Recommendations
    # in the automatically generated Swagger API documentation.
    tags=["Resume Recommendations"],
)


# ==========================================
# API REQUEST MODELS
# ==========================================

# Defines the expected structure of incoming education data.
# Inheriting from BaseModel enables Pydantic data validation.
class EducationRequest(BaseModel):

    # Stores the candidate's school or university name.
    # Defaults to an empty string if the field is omitted.
    school: str = ""

    # Stores the candidate's educational qualification.
    degree: str = ""

    # Stores the actual or expected graduation date.
    graduation_date: str = ""


# Defines the expected structure of incoming work experience data.
class ExperienceRequest(BaseModel):

    # Stores the candidate's job title or position.
    job_title: str = ""

    # Stores the name of the employer or organization.
    company: str = ""

    # Stores the date the candidate began working at the company.
    start_date: str = ""

    # Stores the date the candidate stopped working at the company.
    end_date: str = ""

    # Stores the candidate's job responsibilities,
    # accomplishments, and relevant experience.
    description: str = ""


# Defines the expected structure of the candidate's complete resume.
# FastAPI uses this model to validate incoming candidate information.
class CandidateProfileRequest(BaseModel):

    # Stores the candidate's full name.
    name: str = ""

    # Stores the candidate's email address.
    email: str = ""

    # Stores the candidate's phone number.
    phone: str = ""

    # Stores the candidate's technical skills as a list of strings.
    # Defaults to an empty list if no skills are provided.
    skills: list[str] = []

    # Stores a list of validated EducationRequest objects.
    # Each object represents a separate educational qualification.
    education: list[EducationRequest] = []

    # Stores a list of validated ExperienceRequest objects.
    # Each object represents a separate work experience entry.
    experience: list[ExperienceRequest] = []

    # Stores the candidate's personal, academic,
    # and professional projects as a list of strings.
    projects: list[str] = []

    # Stores the candidate's professional certifications.
    certifications: list[str] = []


# Defines the complete request expected by the recommendation endpoint.
# Both fields are required because they do not have default values.
class RecommendationRequest(BaseModel):

    # Contains the candidate's validated resume information.
    profile: CandidateProfileRequest

    # Contains the selected job's description and requirements.
    job_description: str


# ==========================================
# API RESPONSE MODELS
# ==========================================

# Defines the four categories of recommendations
# that the API is expected to return.
class RecommendationResult(BaseModel):

    # Stores qualifications demonstrated in the resume
    # that are relevant to the selected job.
    matching_qualifications: list[str]

    # Stores job requirements that are not demonstrated
    # in the candidate's resume.
    missing_qualifications: list[str]

    # Stores suggestions for improving how the candidate's
    # existing qualifications and experience are presented.
    resume_improvements: list[str]

    # Stores skills, certifications, and projects that
    # the candidate could develop in the future.
    skills_to_develop: list[str]


# Defines the complete response returned by the API endpoint.
class RecommendationResponse(BaseModel):

    # Wraps all four recommendation categories inside
    # a single field called recommendations.
    recommendations: RecommendationResult


# ==========================================
# CANDIDATE PROFILE CONVERSION
# ==========================================

# Defines a function that converts a Pydantic request model
# into our application's existing CandidateProfile dataclass.
def convert_to_candidate_profile(

    # Specifies that the function expects a validated
    # CandidateProfileRequest object as its input.
    profile: CandidateProfileRequest

# Specifies that the function returns a CandidateProfile object.
) -> CandidateProfile:
    """Convert validated API data into a CandidateProfile object."""

    # Creates and returns a CandidateProfile using the validated
    # information received from the frontend.
    return CandidateProfile(

        # Copies the candidate's name into the new profile.
        name=profile.name,

        # Copies the candidate's email address.
        email=profile.email,

        # Copies the candidate's phone number.
        phone=profile.phone,

        # Copies the candidate's list of skills.
        skills=profile.skills,

        # Converts EducationRequest objects into Education dataclasses.
        # A list comprehension performs this conversion for every entry.
        education=[

            # model_dump() converts the Pydantic object into a dictionary.
            # The ** operator unpacks the dictionary into keyword
            # arguments accepted by the Education constructor.
            Education(**education.model_dump())

            # Iterates through every education entry in the profile.
            for education in profile.education
        ],

        # Converts ExperienceRequest objects into Experience dataclasses.
        experience=[

            # Converts the Pydantic experience object into a dictionary.
            # Unpacks its values into the Experience constructor.
            Experience(**experience.model_dump())

            # Iterates through every work experience entry.
            for experience in profile.experience
        ],

        # Copies the candidate's list of projects.
        projects=profile.projects,

        # Copies the candidate's list of certifications.
        certifications=profile.certifications,
    )


# ==========================================
# AI RECOMMENDATION ENDPOINT
# ==========================================

# Registers the following function as an HTTP POST endpoint.
# POST is used because the frontend sends resume information
# and a job description inside the request body.
@router.post(

    # Defines the endpoint's relative URL.
    # Combined with the router prefix, the complete endpoint is:
    # POST /api/resume/recommend
    "/recommend",

    # Specifies the expected response structure.
    # FastAPI uses this model to validate and serialize the response.
    response_model=RecommendationResponse
)

# Defines the function that handles incoming recommendation requests.
# FastAPI validates the request body using RecommendationRequest
# before passing the resulting object into this function.
def recommend_resume(request: RecommendationRequest):
    """Generate AI resume recommendations for a selected job."""

    # Checks whether the job description is empty.
    # strip() removes whitespace from the beginning and end.
    # The not operator detects an empty resulting string.
    if not request.job_description.strip():

        # Raises an HTTP exception to stop the request.
        raise HTTPException(

            # HTTP 400 means Bad Request.
            # Indicates that the client provided invalid input.
            status_code=400,

            # Provides an understandable error message to the frontend.
            detail="Job description cannot be empty."
        )

    # Converts the validated API request into our existing
    # CandidateProfile dataclass.
    # This allows us to reuse our existing recommendation system.
    profile = convert_to_candidate_profile(request.profile)

    # ==========================================
    # PERSONAL INFORMATION REMOVAL
    # ==========================================

    # Removes the candidate's name before sending the profile to Gemini.
    # The name is unnecessary for comparing job qualifications.
    profile.name = ""

    # Removes the candidate's email address.
    # Gemini does not need contact information to generate recommendations.
    profile.email = ""

    # Removes the candidate's phone number.
    # This reduces unnecessary sharing of personal information.
    profile.phone = ""

    # ==========================================
    # GENERATE AI RECOMMENDATIONS
    # ==========================================

    # Begins a try block to handle errors that may occur
    # while generating personalized recommendations.
    try:

        # Calls the recommendation function from recommender.py.
        # Stores the returned recommendation dictionary.
        recommendations = recommend_resume_improvements(

            # Passes the candidate profile with the three
            # direct personal information fields removed.
            profile,

            # Passes the selected job description so Gemini
            # can compare the candidate against its requirements.
            request.job_description
        )

    # Catches RuntimeError exceptions raised by the recommendation system.
    # These can occur when Gemini's API request fails.
    except RuntimeError as error:

        # Converts the Python exception into an HTTP error response.
        raise HTTPException(

            # HTTP 503 means Service Unavailable.
            # Indicates that the AI recommendation service
            # is temporarily unable to process the request.
            status_code=503,

            # Returns a user-friendly error message to the frontend.
            detail="AI recommendations are temporarily unavailable."

        # Preserves the original exception for debugging.
        ) from error

    # Catches ValueError exceptions raised by the recommendation system.
    # These can occur when Gemini returns invalid JSON
    # or information that fails our validation checks.
    except ValueError as error:

        # Converts the Python exception into an HTTP error response.
        raise HTTPException(

            # HTTP 502 means Bad Gateway.
            # Indicates that our backend received an invalid
            # response from the external AI service.
            status_code=502,

            # Provides a readable error message to the frontend.
            detail="AI returned an invalid recommendation response."

        # Preserves the original exception for debugging.
        ) from error

    # ==========================================
    # RETURN THE API RESPONSE
    # ==========================================

    # Returns the generated recommendations inside a dictionary.
    # FastAPI validates the returned information against
    # RecommendationResponse and serializes it into JSON.
    return {

        # Stores all four recommendation categories under
        # the recommendations key expected by the frontend.
        "recommendations": recommendations
    }