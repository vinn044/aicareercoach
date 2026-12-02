import assert from 'node:assert/strict'
import test from 'node:test'
import { getScoreClass, readJobs, readAnalysis } from '../src/lib/results.js'

const job = { title: 'Test role', company: 'Test company', location: 'Remote', description: 'Test description' }

test('color boundaries use raw cosine scores, including negatives', () => {
  for (const [score, color] of [[-1, 'low'], [0, 'low'], [0.4999, 'low'], [0.5, 'medium'], [0.7499, 'medium'], [0.75, 'high'], [1, 'high']]) {
    assert.equal(getScoreClass(score), `score-${color}`)
  }
})

test('all eight listings survive sorting without changing backend scores or input order', () => {
  const ranked_jobs = [-0.2, 0.75, 0, 0.5, 0.99, 0.3, 0.45, 0.1].map((score, i) => ({ ...job, title: `Role ${i}`, score }))
  const input = { ranked_jobs }
  const result = readAnalysis(input)
  assert.equal(result.ranked_jobs.length, 8)
  assert.deepEqual(result.ranked_jobs.map((j) => j.score), [0.99, 0.75, 0.5, 0.45, 0.3, 0.1, 0, -0.2])
  assert.equal(result.top_match, ranked_jobs[4])
  assert.equal(ranked_jobs[0].score, -0.2)
  assert.equal(new Set(result.ranked_jobs).size, 8)
})

test('absent skills are distinct from explicitly empty skills', () => {
  const unavailable = readAnalysis({ ranked_jobs: [] })
  assert.equal(unavailable.matching_skills, null)
  assert.equal(unavailable.missing_skills, null)
  assert.equal(unavailable.feedback, null)
  assert.equal(unavailable.top_match, null)
  const empty = readAnalysis({ ranked_jobs: [], matching_skills: [], missing_skills: [] })
  assert.deepEqual(empty.matching_skills, [])
  assert.deepEqual(empty.missing_skills, [])
})

test('malformed analysis fails clearly instead of crashing the UI', () => {
  for (const value of [null, {}, { ranked_jobs: {} }, { ranked_jobs: [null] }, { ranked_jobs: [{ ...job, score: '0.5' }] }]) {
    assert.throws(() => readAnalysis(value), /incomplete analysis/)
  }
  const result = readAnalysis({ ranked_jobs: [], profile: { name: {}, skills: 'Python' }, feedback: {}, matching_skills: [null] })
  assert.equal(result.profile.name, '')
  assert.equal(result.profile.skills, null)
  assert.equal(result.feedback, null)
  assert.equal(result.matching_skills, null)
})

test('valid optional backend fields are preserved without generating content', () => {
  const result = readAnalysis({ ranked_jobs: [], missing_skills: ['SQL'], feedback: ['Add project details.'] })
  assert.deepEqual(result.missing_skills, ['SQL'])
  assert.deepEqual(result.feedback, ['Add project details.'])
})

test('job responses handle eight listings, empty lists, and invalid shapes', () => {
  const jobs = Array.from({ length: 8 }, (_, i) => ({ ...job, title: `Role ${i}` }))
  assert.equal(readJobs({ jobs }), jobs)
  assert.deepEqual(readJobs({ jobs: [] }), [])
  for (const value of [null, {}, { jobs: [null] }, { jobs: [{}] }]) {
    assert.throws(() => readJobs(value), /unexpected job list/)
  }
})
