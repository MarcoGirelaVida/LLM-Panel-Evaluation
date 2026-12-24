// Talks to the Python server on this computer.

async function call(method, path, body, signal) {
  const answer = await fetch(`api/${path}`, {
    method, signal,
    headers: body === undefined ? {} : { 'content-type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  }).catch(problem => {
    if (problem.name === 'AbortError') throw problem
    throw new Error('The panel’s server doesn’t answer. Is it still running in the terminal?')
  })
  if (answer.headers.get('content-type')?.includes('text/plain')) return answer.text()
  const content = await answer.json()
  if (!answer.ok) throw new Error(content.problem || JSON.stringify(content.detail) || 'Something went wrong.')
  return content
}
export const get = path => call('GET', path)
export const post = (path, body, signal) => call('POST', path, body ?? {}, signal)
export const patch = (path, body) => call('PATCH', path, body)
export const remove = path => call('DELETE', path)
