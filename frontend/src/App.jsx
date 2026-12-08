import { useEffect, useRef, useState } from 'react'
import './App.css'
import Account from './components/Account'
import CareerScene from './components/CareerScene'
import { getScoreClass, readAnalysis, readJobs } from './lib/results'

const API_URL = '/api'

function App() {
  const [resume, setResume] = useState(null)
  const [jobs, setJobs] = useState([])
  const [jobQuery, setJobQuery] = useState('')
  const [jobLocation, setJobLocation] = useState('')
  const [results, setResults] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  // Track the status of Gemini AI recommendations.
  const [recommendationsLoading, setRecommendationsLoading] = useState(false)
  const [recommendationsError, setRecommendationsError] = useState('')
  const submitting = useRef(false)
  const [search, setSearch] = useState({ query: '', location: '' })
  const [jobsLoading, setJobsLoading] = useState(true)
  const [jobsSource, setJobsSource] = useState('sample')
  const searchChanged = jobQuery.trim() !== search.query || jobLocation.trim() !== search.location
  const [jobsError, setJobsError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    async function loadJobs() {
      try {
        const response = await fetch(`${API_URL}/jobs?${new URLSearchParams(search)}`, { signal: controller.signal })
        const data = await response.json()

        if (!response.ok) {
          throw new Error(typeof data?.detail === 'string' ? data.detail : 'Unable to load available jobs.')
        }

        if (controller.signal.aborted) return
        setJobs(readJobs(data))
        setJobsSource(data.source)
      } catch (err) {
        if (controller.signal.aborted) return
        setJobsError(err instanceof TypeError
          ? 'Could not reach the server. Select Preview Jobs to retry.'
          : err instanceof SyntaxError
            ? 'The backend returned an unreadable job list. Select Preview Jobs to retry.'
            : err.message)
      } finally {
        if (!controller.signal.aborted) setJobsLoading(false)
      }
    }

    loadJobs()
    return () => controller.abort()
  }, [search])

  function previewJobs(event) {
    event.preventDefault()
    if (loading || jobsLoading) return
    setError('')
    setResults(null)
    setJobs([])
    setJobsError('')
    setJobsLoading(true)
    setSearch({ query: jobQuery.trim(), location: jobLocation.trim() })
  }

  // Request personalized AI recommendations for the top-ranked job.
  async function fetchRecommendations(analysis) {
  setRecommendationsLoading(true)
  setRecommendationsError('')

  try {
    const response = await fetch(`${API_URL}/resume/recommend`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        profile: analysis.profile,
        job_description: `${analysis.top_match.title}\n${analysis.top_match.description}`,
      }),
    })

    const data = await response.json()

    // Check whether the recommendation request succeeded.
    if (!response.ok) {
      throw new Error(
        typeof data?.detail === 'string'
          ? data.detail
          : 'Unable to generate AI recommendations.'
      )
    }

    const recommendations = data.recommendations

    // Validate the recommendation data before displaying it.
    if (
      !recommendations ||
      !Array.isArray(recommendations.missing_qualifications) ||
      !Array.isArray(recommendations.resume_improvements) ||
      !Array.isArray(recommendations.skills_to_develop)
    ) {
      throw new Error('Invalid AI recommendation response.')
    }

    // Preserve the existing matching results and add AI feedback.
    setResults((previous) => ({
      ...previous,
      missing_skills: recommendations.missing_qualifications,
      feedback: recommendations.resume_improvements,
      skills_to_develop: recommendations.skills_to_develop,
    }))

  } catch (err) {
    // Recommendation failures should not remove existing job matches.
    setRecommendationsError(
      err.message || 'AI recommendations are currently unavailable.'
    )

  } finally {
    setRecommendationsLoading(false)
  }
}

  async function handleAnalyze() {
    if (submitting.current || jobsLoading || jobsError || searchChanged || !jobs.length) return
    setError('')
    setRecommendationsError('')
    setResults(null)

    if (!resume) {
      setError('Please select a PDF resume first.')
      return
    }

    if (!resume.name.toLowerCase().endsWith('.pdf')) {
      setError('Please upload a PDF resume.')
      return
    }
    if (!resume.size || resume.size > 10 * 1024 * 1024) {
      setError('Choose a nonempty PDF of 10 MB or smaller.')
      return
    }

    submitting.current = true
    const formData = new FormData()
    formData.append('file', resume)
    formData.append('query', search.query)
    formData.append('location', search.location)

    setLoading(true)

    try {
      const response = await fetch(`${API_URL}/resume/match`, {
        method: 'POST',
        body: formData,
      })

      const data = await response.json().catch(() => {
        throw new Error(response.ok
          ? 'The backend returned an unreadable response. Please try again.'
          : `The backend could not complete the analysis (HTTP ${response.status}). Please try again.`)
      })

      if (!response.ok) {
        throw new Error(
          typeof data?.detail === 'string'
            ? data.detail
            : 'Unable to analyze this resume.'
        )
      }

      // Process and display the existing job matching results.
const analysis = readAnalysis(data)
setResults(analysis)

// Generate personalized feedback for the top-ranked job.
if (analysis.top_match) {
  await fetchRecommendations(analysis)
}

    } catch (err) {
      setError(
        err instanceof TypeError
          ? 'Could not reach the server. Please try again.'
          : err.message
      )
    } finally {
      submitting.current = false
      setLoading(false)
    }
  }

  function scrollToAnalyzer() {
    document
      .getElementById('analyze')
      ?.scrollIntoView({ behavior: 'smooth' })
  }

  const similarityScore = results?.top_match?.score ?? 0
  const meterPercent = ((Math.max(-1, Math.min(1, similarityScore)) + 1) / 2) * 100

  return (
    <div className="app">
      <header className="navbar">
        <h2>Pathwise</h2>

        <nav>
          <a href="#home">Home</a>
          <a href="#analyze">Resume Analyzer</a>
          <a href="#jobs">Job Matches</a>
          <a href="#account">Account</a>
        </nav>
      </header>

      <main>
        {/* HERO */}
        <section className="hero-section" id="home">
          <div className="hero-text">
            <h1>Build a stronger resume. Find better job matches.</h1>

            <p>
              Upload your resume and search for roles to see how your experience
              matches available jobs.
            </p>

            <button type="button" onClick={scrollToAnalyzer}>
              Get Started
            </button>
          </div>

          <div className="hero-visual" aria-hidden="true">
            <CareerScene />
          </div>
        </section>

        {/* AVAILABLE JOBS */}
        <section className="jobs-section" id="sample-jobs">
          <div className="section-heading">
            <span className="section-label">Opportunities</span>

            <h2>Available Jobs for Matching</h2>

            <p>
              Start with our eight sample jobs, or enter a title and location to preview
              live listings when available. Leave both fields blank to match sample jobs.
            </p>
          </div>

          <form className="form-card" onSubmit={previewJobs}>
            <div className="job-search">
              <label>
                Job title or keywords
                <input
                  value={jobQuery}
                  disabled={loading}
                  onChange={(event) => { setJobQuery(event.target.value); setResults(null) }}
                  placeholder="e.g. software intern"
                />
              </label>
              <label>
                Location
                <input
                  value={jobLocation}
                  disabled={loading}
                  onChange={(event) => { setJobLocation(event.target.value); setResults(null) }}
                  placeholder="e.g. McAllen, TX"
                />
              </label>
            </div>

            <button type="submit" disabled={loading || jobsLoading}>Preview Jobs</button>
            {searchChanged && <p role="status">Preview your updated search before analyzing.</p>}
          </form>
          {jobsLoading && <p role="status">Loading available jobs...</p>}
          {!jobsLoading && !jobsError && (
            <p role="status">
              {jobs.length} jobs available.{' '}
              {jobsSource === 'adzuna' && (
                <a className="apply-link" href="https://www.adzuna.com/" target="_blank" rel="noreferrer">Jobs by Adzuna</a>
              )}
              {jobsSource === 'sample' && (search.query || search.location) && ' Live search is unavailable. Showing sample jobs.'}
              {!jobs.length && ' Try another search.'}
            </p>
          )}
          {jobsError && (
            <p className="message error-message" role="alert">
              {jobsError}
            </p>
          )}

          <div className="jobs-grid">
            {jobs.map((job, index) => (
              <article
                className="job-card"
                key={`${job.title}-${job.company}-${index}`}
              >
                <h3>{job.title}</h3>

                <p className="job-meta">
                  {job.company} · {job.location}
                </p>

                <p>{job.description}</p>
              </article>
            ))}
          </div>
        </section>

        {/* RESUME ANALYZER */}
        <section className="analyzer-section" id="analyze">
          <div className="section-heading">
            <span className="section-label">Resume Analysis</span>

            <h2>Find where your experience fits.</h2>

            <p>
              Upload a PDF resume to compare your experience against the jobs
              previewed above using semantic matching.
            </p>
          </div>

          <div className="form-card">
            <label htmlFor="resume">Upload Resume</label>

            <input
              id="resume"
              type="file"
              accept=".pdf"
              disabled={loading}
              onChange={(event) => {
                setResume(event.target.files?.[0] ?? null)
                setResults(null)
                setError('')
              }}
            />

            {resume && (
              <p className="selected-file">
                Selected file: <strong>{resume.name}</strong>
              </p>
            )}

            <button
              type="button"
              onClick={handleAnalyze}
              disabled={loading || jobsLoading || !!jobsError || searchChanged || !jobs.length}
            >
              {loading ? 'Analyzing Resume...' : 'Analyze Resume'}
            </button>

            {loading && <p role="status">Analyzing your resume against the available jobs...</p>}

            {error && (
              <p className="message error-message" role="alert">
                {error}
              </p>
            )}

            {results && (
              <div className="parsed-resume" aria-live="polite">
                <h3>Resume Profile</h3>

                <p>
                  <strong>Name:</strong>{' '}
                  {results.profile?.name || 'Not found'}
                </p>

                <p>
                  <strong>Skills:</strong>{' '}
                  {results.profile?.skills?.length
                    ? results.profile.skills.join(', ')
                    : results.profile?.skills ? 'None detected' : 'Skills data unavailable'}
                </p>
              </div>
            )}
          </div>
        </section>

        {/* ANALYSIS RESULTS */}
        <section className="results-section" id="jobs">
          <div className="section-heading">
            <span className="section-label">Your Results</span>
            <h2>Analysis Results</h2>
          </div>

          <div className="results-grid">
            <div className="result-card">
              <h3>Semantic Similarity Score</h3>

              {results?.top_match ? (
                <>
                  <p
                    className={`score ${getScoreClass(similarityScore)}`}
                  >
                    {similarityScore.toFixed(3)}
                  </p>

                  <div
                    className={`score-meter ${getScoreClass(similarityScore)}`}
                    role="meter"
                    aria-label="Semantic cosine similarity"
                    aria-valuemin="-1"
                    aria-valuemax="1"
                    aria-valuenow={Math.max(-1, Math.min(1, similarityScore))}
                    style={{ '--score': `${meterPercent}%` }}
                  />
                  <div className="score-scale" aria-hidden="true"><span>−1</span><span>0</span><span>1</span></div>

                  <p>
                    Top match:{' '}
                    <strong>{results.top_match.title} · {results.top_match.company}</strong>
                  </p>

                  <p className="score-note">
                    Cosine similarity ranges from −1 to 1. Higher values indicate
                    greater semantic similarity. Colors mark scores below 0.50,
                    from 0.50 to below 0.75, and 0.75 or above.
                  </p>
                </>
              ) : (
                <p>
                  Upload a resume to see your top semantic similarity score.
                </p>
              )}
            </div>

            <div className="result-card">
              <h3>Matching Skills</h3>

              {results ? (
                results.matching_skills === null ? (
                  <p>Matching skills data is unavailable.</p>
                ) : results.matching_skills.length > 0 ? (
                  <ul className="skill-list">
                    {results.matching_skills.map((skill, index) => (
                      <li key={`${skill}-${index}`}>{skill}</li>
                    ))}
                  </ul>
                ) : (
                  <p>
                    No recognized skills overlap with the top job yet.
                  </p>
                )
              ) : (
                <p>
                  Shared skills with the top-ranked job will appear here.
                </p>
              )}
            </div>
              <div className="result-card">
                <h3>Missing Skills</h3>
                {recommendationsLoading ? (
    <p role="status">AI is identifying missing qualifications...</p>
  ) : recommendationsError && results ? (
    <p>Unable to generate missing skills analysis.</p>
  ) : results?.missing_skills ? (
    results.missing_skills.length > 0 ? (
      <>
        <p>Qualifications not demonstrated in your resume:</p>

        <ul className="skill-list">
          {results.missing_skills.map((skill, index) => (
            <li key={`${skill}-${index}`}>{skill}</li>
          ))}
        </ul>
      </>
    ) : (
      <p>No missing qualifications identified by AI.</p>
    )
  ) : (
    <p>Upload and analyze your resume to identify missing skills.</p>
  )}
</div>

              <div className="result-card">
              <h3>Resume Feedback</h3>

  {recommendationsLoading ? (
    <p role="status">AI is generating personalized resume feedback...</p>
  ) : recommendationsError && results ? (
    <p role="alert">{recommendationsError}</p>
  ) : results?.feedback != null ? (
    <>
      <h4>Recommended Improvements</h4>

      {Array.isArray(results.feedback) ? (
        results.feedback.length > 0 ? (
          <ul>
            {results.feedback.map((item, index) => (
              <li key={index}>{item}</li>
            ))}
          </ul>
        ) : (
          <p>No specific resume improvements identified.</p>
        )
      ) : (
        <p>{results.feedback}</p>
      )}

      {results.skills_to_develop?.length > 0 && (
        <>
          <h4>Skills to Develop</h4>

          <ul>
            {results.skills_to_develop.map((skill, index) => (
              <li key={index}>{skill}</li>
            ))}
          </ul>
        </>
      )}
    </>
  ) : (
    <p>Upload and analyze your resume to receive personalized AI feedback.</p>
  )}
</div>
</div>

          {results && !results.ranked_jobs.length && (
            <p role="status">No ranked jobs were returned. Preview another search and try again.</p>
          )}

          {results?.ranked_jobs?.length > 0 && (
            <div className="rankings" aria-live="polite">
              <div className="rankings-heading">
                <h3>Your Ranked Job Matches</h3>

                <p>
                  {results.source === 'adzuna' ? (
                    <>Live listings from <a href="https://www.adzuna.com/" target="_blank" rel="noreferrer">Jobs by Adzuna</a>, ordered by semantic similarity.</>
                  ) : (
                    'Sample jobs, ordered by semantic similarity.'
                  )}
                </p>
              </div>

              <ol className="ranking-list">
                {results.ranked_jobs.map((job, index) => {
                  const jobScore = job.score

                  return (
                    <li key={`${job.title}-${job.company}-${index}`}>
                      <div className="ranking-position">
                        {String(index + 1).padStart(2, '0')}
                      </div>

                      <div className="ranking-info">
                        <strong>
                          {results.source === 'adzuna' && job.application_url ? (
                            <a className="job-title-link" href={job.application_url} target="_blank" rel="noreferrer">{job.title}</a>
                          ) : job.title}
                        </strong>

                        <span>
                          {job.company} · {job.location}
                        </span>
                        <p>{job.description}</p>
                        {results.source === 'adzuna' && job.application_url && (
                          <a className="apply-link" href={job.application_url} target="_blank" rel="noreferrer">
                            View job &amp; apply
                          </a>
                        )}
                      </div>

                      <span
                        className={`ranking-score ${getScoreClass(jobScore)}`}
                      >
                        {jobScore.toFixed(3)}
                      </span>
                    </li>
                  )
                })}
              </ol>
            </div>
          )}
        </section>
        <Account />
      </main>
    </div>
  )
}

export default App
