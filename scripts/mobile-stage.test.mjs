import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'
import { seatPose, shotSteps, wheelSteps, wheelTrack } from '../src/components/seminar/seatWheel.ts'

const files = new URL('../public/', import.meta.url)

test('手机舞台使用透明 WebP 三视角与独立日夜背景', () => {
  const people = readdirSync(new URL('portraits/', files)).filter(name => name.endsWith('.glb'))
  assert.equal(people.length, 37)
  function webp(name, w, h, alpha) {
    const data = readFileSync(new URL('stage/' + name + '.webp', files))
    assert.equal(data.toString('ascii', 0, 4), 'RIFF')
    assert.equal(data.toString('ascii', 8, 12), 'WEBP')
    assert.equal(data.readUInt32LE(4) + 8, data.length)
    const frame = data.indexOf('VP8 ')
    assert.ok(frame >= 12, name)
    assert.equal(data.readUInt16LE(frame + 14), w, name)
    assert.equal(data.readUInt16LE(frame + 16), h, name)
    if (alpha) assert.ok(data.indexOf('ALPH') > 0, name)
    return data
  }
  for (const file of people) {
    const images = new Set(['left', 'front', 'right'].map(angle => {
      const image = webp(file.slice(0, -4) + '-' + angle, 608, 480, true)
      return image.toString('base64')
    }))
    assert.equal(images.size, 3, file)
  }
  webp('desk', 1200, 440, true)
  assert.ok(!webp('campus-day', 1664, 896).equals(webp('campus-night', 1664, 896)))
})

const shot = (count, focus, width = 390, height = 338) => ({
  width, height, keys: Array.from({length: count}, (_, i) => String(i)), focus,
})

test('沿较短方向轮转，首尾相邻，同一发言人刷新不重转，换阵容不沿用旧座位', () => {
  assert.equal(wheelSteps(5, 0, 6), 1)
  assert.equal(wheelSteps(0, 5, 6), -1)
  assert.equal(wheelSteps(2, 3, 4), 1)
  assert.equal(wheelSteps(3, 2, 4), -1)
  assert.equal(wheelSteps(2, 2, 4), 0)
  assert.equal(shotSteps(shot(3, 1), shot(4, 2)), 0)
  assert.equal(shotSteps(shot(3, 1), { ...shot(3, 0), keys: ['1', '0', '2'] }), 0)
})

test('2 至 6 人每种换人路径都从旧席平滑切换至新发言人的正面', () => {
  for (let n = 2; n <= 6; n++) {
    for (let from = 0; from < n; from++) {
      for (let to = 0; to < n; to++) {
        if (from === to) continue
        const before = shot(n, from)
        const after = shot(n, to)
        const steps = shotSteps(before, after)
        assert.ok(steps !== 0 && Math.abs(steps) <= n/2)
        for (let i = 0; i < n; i++) {
          const path = wheelTrack(before, after, i)
          const end = path.at(-1)
          assert.deepEqual(path[0], seatPose(before, i))
          if (end.opacity > 0) assert.deepEqual(end, seatPose(after, i))
          if (i === to) {
            assert.equal(end.x, after.width / 2)
            assert.equal(end.view, 'front')
            assert.equal(end.opacity, 1)
          }
          for (let j = 1; j < path.length; j++) {
            const prev = path[j - 1], curr = path[j]
            if (prev.opacity && curr.opacity) assert.ok(Math.abs(curr.x - prev.x) < 20)
          }
        }
      }
    }
  }
})

test('竖屏、横屏和多人全景下各席名称留在可见区', () => {
  for (const [w, h] of [[336, 214], [366, 284], [390, 398], [405, 132]]) {
    for (let count = 1; count <= 6; count++) {
      const group = shot(count, -1, w, h)
      const poses = group.keys.map((_, i) => seatPose(group, i))
      for (let i = 0; i < count; i++) {
        assert.ok(poses[i].x > 24 && poses[i].x < w - 24)
        if (i) assert.ok(poses[i].x > poses[i-1].x)
        assert.ok(poses[i].y + 26 < h)
      }
      group.focus = 0
      for (let i = 0; i < count; i++) {
        const pose = seatPose(group, i)
        if (pose.opacity) assert.ok(pose.x > 36 && pose.x < w - 36)
      }
    }
  }
})
