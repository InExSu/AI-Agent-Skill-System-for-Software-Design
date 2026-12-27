import assert from 'node:assert/strict'
import test from 'node:test'

function cart() {
  const ids = []
  let ready = false
  let faultCount = 0
  let lastFault = null
  function reportFault(code) {
    faultCount += 1
    lastFault = code
  }
  return {
    markReady() { ready = true },
    add(id) {
      if (!ready) return reportFault(101)
      if (typeof id !== 'string' || !id.trim()) return reportFault(401)
      ids.push(id)
    },
    getStatus() { return { ready, ids: [...ids], faultCount, lastFault } },
  }
}

test('failed writes preserve items and count faults separately from their codes', () => {
  const c = cart()
  c.add('A1')
  assert.deepEqual(c.getStatus(), { ready: false, ids: [], faultCount: 1, lastFault: 101 })
  c.markReady()
  c.add('A1')
  assert.deepEqual(c.getStatus(), { ready: true, ids: ['A1'], faultCount: 1, lastFault: 101 })
  c.add(null)
  assert.deepEqual(c.getStatus(), { ready: true, ids: ['A1'], faultCount: 2, lastFault: 401 })
})

test('a diagnostic snapshot cannot mutate the cart or another instance', () => {
  const first = cart()
  const second = cart()
  first.markReady()
  first.add('A1')
  first.getStatus().ids.push('B2')
  assert.deepEqual(first.getStatus(), { ready: true, ids: ['A1'], faultCount: 0, lastFault: null })
  assert.deepEqual(second.getStatus(), { ready: false, ids: [], faultCount: 0, lastFault: null })
})
