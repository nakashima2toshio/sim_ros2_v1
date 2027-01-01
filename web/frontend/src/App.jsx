import { useEffect, useRef, useState } from 'react'

import { shade, toScreen } from './mapMath.js'

const SCALE = 4 // 1 マスを描く画素数
const RECONNECT_MS = 2000
const MAP_RETRY_MS = 1000

const PATROL_TEXT = {
  idle: '待機中',
  running: '巡回中',
  done: '巡回おわり',
  canceled: '中断した',
  failed: '失敗した',
  unknown: '分からない（頼んだ後に切断された。走り続けているかもしれない）',
}

/** /ws につなぎ、届いた状態を返す。切れている間は null。 */
function useRobotState() {
  const [state, setState] = useState(null)

  useEffect(() => {
    let socket
    let timer
    let closed = false // 画面を閉じた後は、もうつなぎ直さない

    function connect() {
      const scheme = location.protocol === 'https:' ? 'wss' : 'ws'
      socket = new WebSocket(`${scheme}://${location.host}/ws`)
      socket.onmessage = (event) => {
        if (!closed) setState(JSON.parse(event.data))
      }
      socket.onclose = () => {
        if (closed) return
        setState(null)
        timer = setTimeout(connect, RECONNECT_MS)
      }
    }
    connect()

    return () => {
      closed = true
      clearTimeout(timer)
      socket.close()
    }
  }, [])

  return state
}

/** 地図を取る。まだ届いていなければ、1 秒ごとに取り直す。 */
function useMap(connected) {
  const [map, setMap] = useState(null)

  useEffect(() => {
    if (!connected) return undefined
    let timer
    let closed = false

    async function load() {
      let next = null
      try {
        const response = await fetch('/api/map')
        if (response.ok) next = await response.json()
      } catch {
        // FastAPI が止まっている。下で取り直す。
      }
      if (closed) return
      if (next) setMap(next)
      else timer = setTimeout(load, MAP_RETRY_MS)
    }
    load()

    return () => {
      closed = true
      clearTimeout(timer)
    }
  }, [connected])

  return map
}

function drawMap(context, map) {
  for (let row = 0; row < map.height; row += 1) {
    for (let column = 0; column < map.width; column += 1) {
      const gray = shade(map.data[row * map.width + column])
      context.fillStyle = `rgb(${gray}, ${gray}, ${gray})`
      // data は左下のマスから始まるので、下の行から描く。
      context.fillRect(
        column * SCALE, (map.height - 1 - row) * SCALE, SCALE, SCALE)
    }
  }
}

function drawRobot(context, map, pose) {
  const { x, y } = toScreen(map, SCALE, pose.x, pose.y)
  context.fillStyle = '#0060e0'
  context.beginPath()
  context.arc(x, y, 8, 0, 2 * Math.PI)
  context.fill()

  context.strokeStyle = '#e00000'
  context.lineWidth = 3
  context.beginPath()
  context.moveTo(x, y)
  // 画面は上下が逆なので、sin のほうだけ引く。
  context.lineTo(x + 20 * Math.cos(pose.yaw), y - 20 * Math.sin(pose.yaw))
  context.stroke()
}

/** 地図とロボットは別の canvas に描く。0.2 秒ごとに地図まで描き直さずに済む。 */
function MapView({ map, pose }) {
  const mapCanvas = useRef(null)
  const robotCanvas = useRef(null)
  const size = { width: map.width * SCALE, height: map.height * SCALE }

  useEffect(() => {
    drawMap(mapCanvas.current.getContext('2d'), map)
  }, [map])

  useEffect(() => {
    const canvas = robotCanvas.current
    const context = canvas.getContext('2d')
    context.clearRect(0, 0, canvas.width, canvas.height)
    if (pose) drawRobot(context, map, pose)
  }, [map, pose])

  return (
    <div className="map">
      <canvas ref={mapCanvas} {...size} />
      <canvas ref={robotCanvas} {...size} className="robot" />
    </div>
  )
}

export default function App() {
  const state = useRobotState()
  const connected = state?.connected ?? false
  const map = useMap(connected)
  const [message, setMessage] = useState('')

  async function post(path, describe) {
    setMessage('')
    try {
      const response = await fetch(path, { method: 'POST' })
      const body = await response.json()
      setMessage(response.ok ? describe(body) : body.detail)
    } catch {
      setMessage('FastAPI につながりません')
    }
  }

  let connection = <span>つながっています</span>
  if (state === null) {
    connection = <span className="bad">FastAPI と切断（2 秒ごとにつなぎ直し中）</span>
  } else if (!connected) {
    connection = <span className="bad">ロボットと切断</span>
  }

  const pose = state?.pose
  const canPatrol = connected && state.patrol !== 'running'

  return (
    <main>
      <section>
        <h1>sim_robot</h1>
        {map ? <MapView map={map} pose={pose} /> : <p>地図を待っています…</p>}
      </section>
      <section>
        <button
          type="button"
          className="stop"
          onClick={() => post('/api/stop', (body) => `停止を送った（キャンセル ${body.canceled} 件）`)}
        >
          緊急停止
        </button>
        <button
          type="button"
          disabled={!canPatrol}
          onClick={() => post('/api/patrol', () => '巡回を頼んだ')}
        >
          巡回開始
        </button>
        <p role="status">{message}</p>
        <dl>
          <dt>接続</dt>
          <dd>{connection}</dd>
          <dt>位置</dt>
          <dd>
            {pose
              ? `x = ${pose.x.toFixed(2)}、y = ${pose.y.toFixed(2)}、向き = ${((pose.yaw * 180) / Math.PI).toFixed(0)}°`
              : '分からない'}
          </dd>
          <dt>巡回</dt>
          <dd>{state ? PATROL_TEXT[state.patrol] : '分からない'}</dd>
          <dt>向かっている地点（0 から）</dt>
          <dd>{state?.waypoint ?? '—'}</dd>
          {state?.reason && (
            <>
              <dt>失敗の理由</dt>
              <dd className="bad">{state.reason}</dd>
            </>
          )}
        </dl>
      </section>
    </main>
  )
}
