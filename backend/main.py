# Imports asdict to convert dataclass objects into Python dictionaries.
from dataclasses import asdict

# Imports lru_cache to cache function results.
# This prevents the embedding model from being loaded repeatedly.
from functools import lru_cache

# Imports Path to create and manage filesystem paths.
from pathlib import Path

# Imports TemporaryDirectory to create temporary folders
# that are automatically deleted after use.
from tempfile import TemporaryDirectory


# Imports FastAPI to create the backend API application.
# Form allows the API to receive form data from the frontend.
# HTTPException allows the API to return HTTP error responses.
# UploadFile allows the API to receive uploaded files.
from fastapi import FastAPI, Form, HTTPException, UploadFile

# Imports Cross-Origin Resource Sharing middleware.
# This allows the frontend and backend to communicate
# even though they run on different local ports.
from fastapi.middleware.cors import CORSMiddleware


# Imports the function responsible for loading the embedding model
# and the function responsible for ranking jobs against a resume.
from matching.embeddings import load_embedding_model, rank_jobs

# Imports the JobListing data model and predefined sample jobs.
# Sample jobs allow the application to operate without live job data.
from matching.sample_jobs import JobListing, SAMPLE_JOBS

# Imports our PDF text extraction function.
from resume_parser.extractor import extract_text_from_pdf

# Imports our rule-based technical skill extraction function.
from resume_parser.parser import extract_skills

# Imports our resume processing service.
# This service uses Gemini AI with a rule-based parsing fallback.
from resume_parser.service import process_resume_text

# Imports the Adzuna job search functionality.
# JobSearchError represents errors from the job search service.
# configured checks whether Adzuna credentials are available.
# The configured function is renamed to adzuna_configured for clarity.
# search_jobs retrieves job listings from Adzuna.
from backend.adzuna import JobSearchError, configured as adzuna_configured, search_jobs

# Imports our AI recommendation router.
# Renames it to recommendations_router to identify its purpose.
from backend.recommendations import router as recommendations_router


# ==========================================
# FASTAPI APPLICATION INITIALIZATION
# ==========================================

# Creates the main FastAPI application.
# The title appears in the automatically generated API documentation.
app = FastAPI(title="AI Career Coach API")

# Registers our AI recommendation router with the main application.
# This makes POST /api/resume/recommend available to the frontend.
app.include_router(recommendations_router)


# ==========================================
# CORS CONFIGURATION
# ==========================================

# Adds middleware that controls which external origins
# are allowed to communicate with our backend.
app.add_middleware(

    # Specifies that we are configuring CORS middleware.
    CORSMiddleware,

    # Defines the frontend origins allowed to access the API.
    # An origin includes the protocol, hostname, and port.
    allow_origins=[

        # Allows the default Vite development server.
        "http://localhost:5173",

        # Allows access using the local loopback IP address.
        "http://127.0.0.1:5173",

        # Allows an alternative Vite development server port.
        "http://localhost:5174",

        # Allows the alternative port using the loopback IP address.
        "http://127.0.0.1:5174",
    ],

    # Allows GET requests for retrieving information
    # and POST requests for submitting information.
    allow_methods=["GET", "POST"],

    # Allows requests containing any HTTP request header.
    # The asterisk represents all headers.
    allow_headers=["*"],
)


# ==========================================
# HEALTH CHECK ENDPOINT
# ==========================================

# Registers an HTTP GET endpoint at /api/health.
@app.get("/api/health")

# Defines the function that handles health check requests.
def health():

    # Returns a simple dictionary indicating that the API is responding.
    # FastAPI automatically converts the dictionary into JSON.
    return {"status": "ok"}


# ==========================================
# JOB PAYLOAD CONVERSION
# ==========================================

# Defines a function that converts a JobListing object into a dictionary.
# The job parameter contains the job listing information.
# The score parameter optionally contains its semantic similarity score.
# float | None means the score can be a floating-point number or None.
# The default value of None allows the function to be called without a score.
# The return annotation indicates that the function returns a dictionary.
def job_payload(job: JobListing, score: float | None = None) -> dict:

    # Converts the JobListing dataclass into a Python dictionary.
    # Stores the resulting dictionary in the payload variable.
    payload = asdict(job)

    # Checks whether a similarity score was provided.
    # Using is not None allows a valid score of zero to be included.
    if score is not None:

        # Adds the similarity score to the job dictionary.
        payload["score"] = score

    # Returns the job information in a format that can be
    # serialized into JSON and sent to the frontend.
    return payload


# ==========================================
# EMBEDDING MODEL INITIALIZATION
# ==========================================

# Caches the result of the following function.
# maxsize=1 allows one cached result to be stored.
# Because this function has no arguments, subsequent calls
# normally reuse the same loaded embedding model.
@lru_cache(maxsize=1)

# Defines a function responsible for retrieving the embedding model.
def matching_model():

    # Loads and returns the embedding model.
    # Loading model weights can be expensive, so caching
    # reduces repeated loading time and resource usage.
    return load_embedding_model()


# ==========================================
# PDF UPLOAD VALIDATION AND RESUME PARSING
# ==========================================

# Defines a function that accepts an uploaded resume file.
# UploadFile is FastAPI's representation of an uploaded file.
def parse_uploaded_resume(file: UploadFile):
    """Validate an uploaded PDF and return the existing parsed profile."""

    # Begins a try block paired with a finally block.
    # This ensures the uploaded file is closed when processing finishes,
    # even if an exception occurs.
    try:

        # Checks whether the uploaded filename ends with .pdf.
        # file.filename retrieves the original uploaded filename.
        # or "" provides an empty string if the filename is missing.
        # lower() makes the extension check case-insensitive.
        # endswith(".pdf") checks for the required file extension.
        if not (file.filename or "").lower().endswith(".pdf"):

            # Rejects files that do not have a PDF extension.
            raise HTTPException(

                # HTTP 400 indicates that the client submitted invalid input.
                status_code=400,

                # Provides an understandable error message to the frontend.
                detail="Please upload a PDF resume.",
            )

        # Reads the uploaded file's binary contents.
        # 1024 bytes equals one kibibyte.
        # 10 * 1024 * 1024 represents 10 mebibytes.
        # One additional byte is read to detect oversized files
        # without reading the entire contents of a very large file.
        contents = file.file.read(10 * 1024 * 1024 + 1)

        # Checks whether the uploaded file exceeds the allowed size.
        # len(contents) returns the number of bytes that were read.
        if len(contents) > 10 * 1024 * 1024:

            # Rejects files that exceed the upload size limit.
            raise HTTPException(

                # HTTP 413 indicates that the submitted content is too large.
                status_code=413,

                # Informs the user of the maximum permitted file size.
                detail="The PDF must be 10 MB or smaller.",
            )

        # Checks whether the uploaded file contains any bytes.
        # An empty bytes object evaluates to False.
        if not contents:

            # Rejects empty uploaded files.
            raise HTTPException(

                # HTTP 400 indicates invalid client input.
                status_code=400,

                # Explains why the uploaded file was rejected.
                detail="The uploaded file is empty.",
            )

        # Creates a temporary directory for storing the uploaded PDF.
        # The with statement automatically cleans up the directory
        # and its contents when the block finishes.
        with TemporaryDirectory() as directory:

            # Converts the temporary directory into a Path object.
            # The / operator joins the directory with the filename.
            # Uses a fixed filename instead of trusting the uploaded filename.
            pdf_path = Path(directory) / "resume.pdf"

            # Writes the uploaded binary contents into the temporary PDF.
            pdf_path.write_bytes(contents)

            # Begins a try block to handle PDF extraction errors.
            try:

                # Converts the Path object into a string.
                # Calls our PDF extractor to retrieve readable resume text.
                # Stores the extracted text in the text variable.
                text = extract_text_from_pdf(str(pdf_path))

            # Catches exceptions that occur during PDF text extraction.
            # Stores the original exception in the exc variable.
            except Exception as exc:

                # Converts the extraction error into an HTTP error response.
                raise HTTPException(

                    # HTTP 400 indicates that the PDF could not be processed.
                    status_code=400,

                    # Provides a readable message instead of exposing
                    # the underlying Python exception to the frontend.
                    detail="Could not read this PDF. Try an unencrypted PDF.",

                # Preserves the original exception for debugging purposes.
                ) from exc

        # At this point, the temporary directory has been cleaned up.
        # The extracted resume text remains available in memory.

        # Checks whether the extracted text contains readable information.
        # strip() removes whitespace from the beginning and end.
        # An empty resulting string indicates that no text was extracted.
        if not text.strip():

            # Rejects PDFs that do not contain readable embedded text.
            raise HTTPException(

                # HTTP 400 indicates invalid or unsupported input.
                status_code=400,

                # Explains that the application requires a text-based PDF.
                detail="No readable text found. Upload a text-based PDF.",
            )

        # Passes the extracted resume text to our resume processing service.
        # The service attempts Gemini AI parsing first.
        # If a handled exception occurs, it uses the rule-based parser.
        # Returns the resulting CandidateProfile object.
        return process_resume_text(text)

    # Executes whether the try block succeeds, returns, or raises an error.
    finally:

        # Closes the uploaded file to release its associated resources.
        file.file.close()


# ==========================================
# JOB SEARCH AND SAMPLE DATA FALLBACK
# ==========================================

# Defines a function that retrieves jobs based on search criteria.
# query represents the desired job title or search keywords.
# location represents the desired geographic location.
# Both parameters are expected to be strings.
# Returns a tuple containing a list of JobListing objects
# and a string identifying the source of those jobs.
def requested_jobs(query: str, location: str) -> tuple[list[JobListing], str]:
    """Use live jobs only for an explicit search, with a runnable offline demo."""

    # Checks whether both the job query and location are empty.
    # strip() removes unnecessary surrounding whitespace.
    # The and operator requires both conditions to be true.
    if not query.strip() and not location.strip():

        # Returns predefined sample jobs when no search was requested.
        # The string "sample" identifies the source of the job listings.
        return SAMPLE_JOBS, "sample"

    # Checks whether the Adzuna job search service is configured.
    # This allows the application to operate without Adzuna credentials.
    if not adzuna_configured():

        # Returns sample jobs when live job searching is unavailable
        # because the service has not been configured.
        return SAMPLE_JOBS, "sample"

    # Begins a try block to handle potential job search errors.
    try:

        # Calls the Adzuna job search function.
        # Uses "software engineer" if the query is an empty string.
        # Uses "Texas" if the location is an empty string.
        # list() converts the returned job collection into a Python list.
        # Stores the resulting job listings in the jobs variable.
        jobs = list(search_jobs(query or "software engineer", location or "Texas"))

    # Catches errors raised by the Adzuna job search service.
    except JobSearchError as error:

        # Returns HTTP 502 to indicate a failure involving
        # the external job search service.
        # str(error) converts the exception into a readable string.
        # from error preserves the original exception.
        raise HTTPException(status_code=502, detail=str(error)) from error

    # Returns the retrieved job listings and identifies Adzuna
    # as the source of the live job data.
    return jobs, "adzuna"


# ==========================================
# JOB LISTING ENDPOINT
# ==========================================

# Registers an HTTP GET endpoint at /api/jobs.
@app.get("/api/jobs")

# Defines the function that handles job listing requests.
# query and location are optional URL query parameters.
# Both default to empty strings when not provided.
def list_jobs(query: str = "", location: str = ""):
    """Search current U.S. Adzuna jobs, with sample data as an offline fallback."""

    # Calls requested_jobs() using the supplied search criteria.
    # Tuple unpacking assigns the returned job list to jobs
    # and the source identifier to source.
    jobs, source = requested_jobs(query, location)

    # Returns a dictionary containing the job listings
    # and information about their source.
    return {

        # Uses a list comprehension to convert every JobListing
        # object into a dictionary using job_payload().
        "jobs": [job_payload(job) for job in jobs],

        # Identifies whether the jobs came from Adzuna or sample data.
        "source": source,

        # Returns True when the job listings came from Adzuna.
        # Allows the frontend to display the appropriate attribution.
        "attribution_required": source == "adzuna",
    }


# ==========================================
# RESUME PARSING ENDPOINT
# ==========================================

# Registers an HTTP POST endpoint at /api/resume/parse.
# POST allows the frontend to submit an uploaded resume.
@app.post("/api/resume/parse")

# Defines the function that handles resume-only parsing requests.
# The file parameter represents the uploaded PDF resume.
def parse_resume_endpoint(file: UploadFile):
    """Keep the original parser-only endpoint available for the current UI."""

    # Validates the uploaded PDF and extracts its resume information.
    # Calls to_dict() to convert the resulting CandidateProfile
    # into a dictionary that FastAPI can serialize into JSON.
    return parse_uploaded_resume(file).to_dict()


# ==========================================
# RESUME AND JOB MATCHING ENDPOINT
# ==========================================

# Registers an HTTP POST endpoint at /api/resume/match.
# This endpoint processes a resume and ranks relevant jobs.
@app.post("/api/resume/match")

# Defines the function responsible for resume and job matching requests.
def match_uploaded_resume(

    # Receives the uploaded PDF resume from the frontend.
    file: UploadFile,

    # Receives the job search query as form data.
    # Defaults to an empty string if no query is supplied.
    query: str = Form(default=""),

    # Receives the desired job location as form data.
    # Defaults to an empty string if no location is supplied.
    location: str = Form(default=""),
):

    # Validates the uploaded resume and extracts its readable text.
    # Processes the text using Gemini AI or the rule-based fallback.
    # Stores the resulting CandidateProfile in the profile variable.
    profile = parse_uploaded_resume(file)

    # Retrieves live or sample jobs using the supplied search criteria.
    # Tuple unpacking separates the job listings and source identifier.
    jobs, source = requested_jobs(query, location)

    # Checks whether the job search returned any job listings.
    # An empty list evaluates to False.
    if not jobs:

        # Returns HTTP 404 when no jobs are available for matching.
        # Prevents the application from attempting to rank an empty list.
        raise HTTPException(status_code=404, detail="No jobs found. Try a different search.")

    # Calls the existing semantic job matching system.
    # Passes the candidate profile, available jobs, and embedding model.
    # matching_model() retrieves the cached embedding model.
    # rank_jobs() calculates similarity scores and sorts the jobs.
    # Stores the ranked results in ranked_jobs.
    ranked_jobs = rank_jobs(profile, jobs, matching_model())

    # Retrieves the first job from the ranked results.
    # Python lists use zero-based indexing.
    # The first job represents the highest-ranked match.
    top_match = ranked_jobs[0]


    # ==========================================
    # MATCHING SKILLS ANALYSIS
    # ==========================================

    # Creates a formatted string containing the top job's title
    # and description, separated by a newline character.
    # top_match.job accesses the JobListing inside the ranked result.
    top_job_text = f"{top_match.job.title}\n{top_match.job.description}"

    # Calls extract_skills() to identify recognized technical skills
    # mentioned in the top-ranked job's title and description.
    # casefold() normalizes capitalization for case-insensitive comparison.
    # The curly braces create a set comprehension.
    # A set removes duplicates and supports efficient membership checks.
    top_job_skills = {skill.casefold() for skill in extract_skills(top_job_text)}

    # Creates a list containing skills shared by the candidate
    # and the top-ranked job.
    matching_skills = [

        # Preserves the original spelling of the candidate's skill.
        skill

        # Iterates through every skill extracted from the resume.
        for skill in profile.skills

        # Includes the skill only if its case-normalized version
        # exists in the set of recognized job skills.
        if skill.casefold() in top_job_skills
    ]


    # ==========================================
    # RETURN THE COMPLETE MATCHING RESULTS
    # ==========================================

    # Returns a dictionary containing the complete resume analysis.
    # FastAPI automatically serializes the dictionary into JSON.
    return {

        # Converts the CandidateProfile into a dictionary.
        # Includes the candidate's extracted resume information.
        "profile": profile.to_dict(),

        # Converts the highest-ranked job into a dictionary.
        # Includes its calculated semantic similarity score.
        "top_match": job_payload(top_match.job, top_match.score),

        # Returns the list of recognized skills shared by
        # the candidate and the top-ranked job.
        "matching_skills": matching_skills,

        # Returns all ranked jobs and their similarity scores.
        "ranked_jobs": [

            # Converts each ranked job into a dictionary
            # containing its job information and similarity score.
            job_payload(ranked.job, ranked.score)

            # Iterates through every job in the ranked results.
            for ranked in ranked_jobs
        ],

        # Identifies whether the matched jobs came from
        # live Adzuna listings or predefined sample data.
        "source": source,
    }