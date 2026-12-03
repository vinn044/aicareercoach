export function getScoreClass(score) {
  if (score < 0.5) return 'score-low'
  if (score < 0.75) return 'score-medium'
  return 'score-high'
}

export function isStringList(value) {
  return Array.isArray(value) && value.every((item) => typeof item === 'string')
}

function isJob(job) {
  return job && ['title', 'company', 'location', 'description'].every(
    (field) => typeof job[field] === 'string'
  ) && (job.application_url == null || typeof job.application_url === 'string')
}

export function readJobs(data) {
  if (!Array.isArray(data?.jobs) || !data.jobs.every(isJob)) {
    throw new Error('The backend returned an unexpected job list. Please try again.')
  }
  return data.jobs
}

export function readAnalysis(data) {
  if (!data || !Array.isArray(data.ranked_jobs) || !data.ranked_jobs.every(
    (job) => isJob(job) && Number.isFinite(job.score)
  )) {
    throw new Error('The backend returned incomplete analysis results. Please try again.')
  }
  // Preserve every returned listing and score; sort a copy for display only.
  const rankedJobs = [...data.ranked_jobs].sort((a, b) => b.score - a.score)
  return {
    ...data,
    ranked_jobs: rankedJobs,
    top_match: rankedJobs[0] ?? null,
    profile: {
  // Preserve the complete candidate profile for AI recommendations.
  ...data.profile,

  // Keep the existing validation for the frontend.
  name: typeof data.profile?.name === 'string' ? data.profile.name : '',
  skills: isStringList(data.profile?.skills) ? data.profile.skills : null,
  },
    matching_skills: isStringList(data.matching_skills) ? data.matching_skills : null,
    missing_skills: isStringList(data.missing_skills) ? data.missing_skills : null,
    feedback: typeof data.feedback === 'string' || isStringList(data.feedback) ? data.feedback : null,
  }
}
