"""Structured data passed from the resume parser into the matching code."""
# Imports the JSON library, which allows Python data to be
# converted into JSON-formatted strings.
import json

# Imports dataclass to automatically generate class methods.
# Imports default values for class attributes.
# Imports asdict to convert dataclass objects into dictionaries.
from dataclasses import dataclass, field, asdict


# The dataclass decorator automatically generates methods such as
# __init__(), __repr__(), and __eq__() for the Education class.
@dataclass

# Defines a class that stores a candidate's educational information.
class Education:

    # Stores the name of the school, college, or university.
    # Defaults to an empty string if the information is unavailable.
    school: str = ""

    # Stores the degree earned or currently being pursued.
    degree: str = ""

    # Stores the candidate's actual or expected graduation date.
    graduation_date: str = ""


# Automatically generates standard class methods for Experience.
@dataclass

# Defines a class that stores information about a candidate's work history.
class Experience:

    # Stores the candidate's job title or position.
    job_title: str = ""

    # Stores the name of the company or organization.
    company: str = ""

    # Stores the date the candidate started working at the company.
    start_date: str = ""

    # Stores the date the candidate stopped working at the company.
    end_date: str = ""

    # Stores a description of the candidate's responsibilities,
    # accomplishments, and relevant work experience.
    description: str = ""


# Automatically generates standard class methods for CandidateProfile.
@dataclass

# Defines the main data model used to store all parsed resume information.
class CandidateProfile:
    """Parsed resume information that becomes the input to semantic matching."""

    # Stores the candidate's full name.
    name: str = ""

    # Stores the candidate's email address.
    email: str = ""

    # Stores the candidate's phone number.
    phone: str = ""

    # Stores the candidate's programming languages,
    # technical skills, and other relevant abilities.
    # list[str] indicates that the list contains strings.
    # default_factory=list creates a separate empty list for each candidate.
    skills: list[str] = field(default_factory=list)

    # Stores a list of Education objects.
    # Each object represents a separate educational qualification.
    education: list[Education] = field(default_factory=list)

    # Stores a list of Experience objects.
    # Each object represents a separate job or work experience.
    experience: list[Experience] = field(default_factory=list)

    # Stores the candidate's personal, academic,
    # and professional projects as a list of strings.
    projects: list[str] = field(default_factory=list)

    # Stores the candidate's professional certifications
    # and other relevant credentials as a list of strings.
    certifications: list[str] = field(default_factory=list)

    # Defines a method that converts the CandidateProfile
    # object into a Python dictionary.
    # self refers to the current CandidateProfile object.
    def to_dict(self):

        # Converts all dataclass attributes into dictionary entries.
        # Nested Education and Experience objects are also
        # automatically converted into dictionaries.
        return asdict(self)

    # Defines a method that converts the CandidateProfile
    # object into a JSON-formatted string.
    def to_json(self):

        # Calls to_dict() to convert the candidate profile into a dictionary.
        # json.dumps() converts the dictionary into a JSON string.
        # indent=4 formats the JSON using four spaces for readability.
        return json.dumps(self.to_dict(), indent=4)