import { useState, useEffect, useRef } from 'react'

// Simple synthesized web audio generator for ambient café sounds (coffee shop warmth)
export default function LoFiPlayer() {
  const [isPlaying, setIsPlaying] = useState(false)
  const [soundMode, setSoundMode] = useState('rain') // rain, vinyl, waves
  const audioCtxRef = useRef(null)
  const gainNodeRef = useRef(null)
  const sourceRef = useRef(null)

  const stopAudio = () => {
    if (sourceRef.current) {
      try { sourceRef.current.stop() } catch {}
      sourceRef.current.disconnect()
      sourceRef.current = null
    }
    if (audioCtxRef.current && audioCtxRef.current.state !== 'closed') {
      audioCtxRef.current.suspend()
    }
    setIsPlaying(false)
  }

  const startAudio = () => {
    const AudioContext = window.AudioContext || window.webkitAudioContext
    if (!AudioContext) return

    if (!audioCtxRef.current) {
      audioCtxRef.current = new AudioContext()
    }
    const ctx = audioCtxRef.current
    if (ctx.state === 'suspended') {
      ctx.resume()
    }

    // Generate brown/pink noise for cozy ambient background
    const bufferSize = ctx.sampleRate * 3
    const buffer = ctx.createBuffer(1, bufferSize, ctx.sampleRate)
    const output = buffer.getChannelData(0)
    let lastOut = 0.0

    for (let i = 0; i < bufferSize; i++) {
      const white = Math.random() * 2 - 1
      // Brown noise filter for warm gentle rain / coffee grinder hum
      output[i] = (lastOut + 0.02 * white) / 1.02
      lastOut = output[i]
      output[i] *= 3.5 // boost gain
    }

    const whiteNoise = ctx.createBufferSource()
    whiteNoise.buffer = buffer
    whiteNoise.loop = true

    // Lowpass filter for cozy muffled coffee shop warmth
    const filter = ctx.createBiquadFilter()
    filter.type = 'lowpass'
    filter.frequency.value = soundMode === 'rain' ? 420 : 680

    const gainNode = ctx.createGain()
    gainNode.gain.setValueAtTime(0.08, ctx.currentTime)

    whiteNoise.connect(filter)
    filter.connect(gainNode)
    gainNode.connect(ctx.destination)

    whiteNoise.start(0)
    sourceRef.current = whiteNoise
    gainNodeRef.current = gainNode
    setIsPlaying(true)
  }

  const toggle = () => {
    if (isPlaying) {
      stopAudio()
    } else {
      startAudio()
    }
  }

  useEffect(() => {
    return () => {
      stopAudio()
    }
  }, [])

  return (
    <div className="lofi-widget">
      <button 
        className={`lofi-pill ${isPlaying ? 'lofi-pill--active' : ''}`}
        onClick={toggle}
        title={isPlaying ? "Mute Lo-Fi Café Ambience" : "Play Lo-Fi Café Ambience"}
      >
        <span className="lofi-disc">{isPlaying ? '📻' : '🎧'}</span>
        <span className="lofi-label">{isPlaying ? 'Café Ambience Playing' : 'Cozy Ambience'}</span>
        {isPlaying && (
          <div className="lofi-equalizer">
            <span /><span /><span />
          </div>
        )}
      </button>
    </div>
  )
}
