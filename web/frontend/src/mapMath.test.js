import assert from 'node:assert/strict'
import { test } from 'node:test'

import { toScreen } from './mapMath.js'

const map = {
  width: 128,
  height: 128,
  resolution: 0.05,
  origin: { x: -3.2, y: -3.2 },
}

function assertNear(actual, expected) {
  // 割り算の誤差があるので、差が小さいことで比べる。
  assert.ok(Math.abs(actual.x - expected.x) < 1e-6, `x = ${actual.x}`)
  assert.ok(Math.abs(actual.y - expected.y) < 1e-6, `y = ${actual.y}`)
}

test('原点は、画面の中央になる', () => {
  assertNear(toScreen(map, 4, 0, 0), { x: 256, y: 256 })
})

test('地図の左上の角は、画面の左上になる', () => {
  assertNear(toScreen(map, 4, -3.2, 3.2), { x: 0, y: 0 })
})
