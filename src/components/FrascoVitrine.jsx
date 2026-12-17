import { useEffect, useRef } from 'react'
import gsap from 'gsap'
import { asset } from '../asset.js'
import { enquadrar, posicaoTampa } from './vitrine.js'

// Frasco da casa como imagens renderizadas no Blender (Cycles): vidro, líquido e metal iguais à prévia aprovada.
// A rolagem escolhe o quadro da tampa (saindo, pousando, voltando); entre dois quadros há uma mistura suave.
// O primeiro quadro baixa primeiro e aparece na hora; os outros chegam aos poucos, sem travar a página.
export default function FrascoVitrine({ slug, info, rolagem, celular, nome }) {
  const tela = useRef()

  useEffect(() => {
    const c = tela.current
    const ctx = c.getContext('2d')
    const n = info.quadros
    const url = (i) => asset(`vitrine/${slug}/q${String(i).padStart(2, '0')}.webp?v=${info.versao || 1}`)
    const imgs = new Array(n)
    let vivo = true
    let caixa = null
    let larg = 0
    let alt = 0
    let dpr = 1
    let ultimo = -1

    const medir = () => {
      const r = c.getBoundingClientRect()
      dpr = Math.min(window.devicePixelRatio || 1, 2)
      larg = r.width
      alt = r.height
      c.width = Math.round(larg * dpr)
      c.height = Math.round(alt * dpr)
      caixa = enquadrar(info, larg, alt, celular)
      ultimo = -1
    }

    // quadro carregado mais perto de i (enquanto os do meio ainda chegam)
    const perto = (i) => {
      for (let d = 0; d < n; d++) {
        if (imgs[i - d]) return imgs[i - d]
        if (imgs[i + d]) return imgs[i + d]
      }
      return null
    }

    let alvoAnterior = -1
    let mudou = 0
    let mostrado = -1
    const desenhar = () => {
      if (!caixa) return
      const agora = performance.now()
      const alvo = posicaoTampa(rolagem.s) * (n - 1)
      if (Math.abs(alvo - alvoAnterior) > 0.0005) {
        mudou = agora
        alvoAnterior = alvo
      }
      let f = alvo
      if (agora - mudou > 120) {
        // a rolagem parou: assenta no quadro mais perto (nunca fica com duas tampas sobrepostas)
        const r = Math.round(alvo)
        f = mostrado < 0 ? r : mostrado + (r - mostrado) * 0.25
        if (Math.abs(f - r) < 0.01) f = r
      }
      mostrado = f
      if (Math.abs(f - ultimo) < 0.001) return
      const a = Math.floor(f)
      // mistura mais curta entre um quadro e outro: menos tempo com a tampa "dupla" durante o movimento
      const t = Math.min(1, Math.max(0, (f - a - 0.5) * 1.6 + 0.5))
      const A = perto(a)
      if (!A) return
      const B = t > 0.01 && imgs[a + 1] && imgs[a] ? imgs[a + 1] : null
      const { k, x0, y0 } = caixa
      const w = info.largura * k
      const h = info.altura * k
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
      ctx.globalCompositeOperation = 'source-over'
      ctx.globalAlpha = 1
      ctx.clearRect(0, 0, larg, alt)
      if (B) {
        // mistura certa de duas imagens com transparência: (1 - t)·A + t·B
        ctx.globalAlpha = 1 - t
        ctx.drawImage(A, x0, y0, w, h)
        ctx.globalCompositeOperation = 'lighter'
        ctx.globalAlpha = t
        ctx.drawImage(B, x0, y0, w, h)
      } else {
        ctx.drawImage(A, x0, y0, w, h)
      }
      ultimo = B || A === imgs[a] ? f : -1
    }

    const carregar = (i) =>
      new Promise((pronto) => {
        const im = new Image()
        im.decoding = 'async'
        im.src = url(i)
        im.decode()
          .then(() => {
            if (!vivo) return
            imgs[i] = im
            ultimo = -1
          })
          .catch(() => {})
          .finally(pronto)
      })

    // ordem: primeiro quadro, último (tampa pousada), depois os do meio dividindo ao meio
    const ordem = [0, n - 1]
    const fila = [[0, n - 1]]
    while (fila.length) {
      const [a, b] = fila.shift()
      if (b - a < 2) continue
      const m = (a + b) >> 1
      ordem.push(m)
      fila.push([a, m], [m, b])
    }
    ;(async () => {
      await carregar(0)
      // os outros em pares, para não disputar a rede com o resto da página
      for (let i = 1; i < ordem.length && vivo; i += 2) {
        await Promise.all(ordem.slice(i, i + 2).map(carregar))
      }
    })()

    medir()
    const obs = new ResizeObserver(medir)
    obs.observe(c)
    gsap.ticker.add(desenhar)
    return () => {
      vivo = false
      obs.disconnect()
      gsap.ticker.remove(desenhar)
    }
  }, [slug, info, rolagem, celular])

  return <canvas ref={tela} className="vitrine" role="img" aria-label={`Frasco do ${nome}`} />
}
