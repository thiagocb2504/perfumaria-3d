import { useEffect, useRef } from 'react'
import gsap from 'gsap'
import { asset } from '../asset.js'
import { enquadrar, posicaoTampa } from './vitrine.js'

// Frasco da casa como imagens renderizadas no Blender (Cycles): vidro, líquido e metal iguais à prévia aprovada.
//
// modo "tampa" (atual): o frasco sem tampa fica parado e a tampa é um recorte que anda e gira pelo caminho
// exato medido no Blender, a cada instante da rolagem (sem saltos, sem tampa "dupla"). Há recortes da tampa
// em várias posições; entre dois deles a aparência se mistura sem mudar a posição. No começo e no fim entram
// as imagens inteiras (tampa encaixada / tampa pousada com reflexo na pedra).
// modo antigo (quadros qNN): um quadro inteiro por posição, com mistura entre vizinhos.
export default function FrascoVitrine({ slug, info, rolagem, celular, nome }) {
  const tela = useRef()

  useEffect(() => {
    const c = tela.current
    const ctx = c.getContext('2d')
    const v = info.versao || 1
    const url = (nomeArq) => asset(`vitrine/${slug}/${nomeArq}.webp?v=${v}`)
    const modoTampa = info.modo === 'tampa'
    const tampas = info.tampas || []
    const n = modoTampa ? 0 : info.quadros
    const imgs = {}
    let vivo = true
    let caixa = null
    let larg = 0
    let alt = 0
    let dpr = 1
    let ultimo = -1
    const aux = document.createElement('canvas') // montagem fora da tela (para misturar sem transparência errada)
    const actx = aux.getContext('2d')
    const mix = document.createElement('canvas') // as duas aparências da tampa misturadas no mesmo lugar
    const mctx = mix.getContext('2d')

    const medir = () => {
      const r = c.getBoundingClientRect()
      dpr = Math.min(window.devicePixelRatio || 1, 2)
      larg = r.width
      alt = r.height
      c.width = aux.width = mix.width = Math.round(larg * dpr)
      c.height = aux.height = mix.height = Math.round(alt * dpr)
      caixa = enquadrar(info, larg, alt, celular)
      ultimo = -1
    }

    const carregar = (nomeArq) =>
      new Promise((pronto) => {
        const im = new Image()
        im.decoding = 'async'
        im.src = url(nomeArq)
        im.decode()
          .then(() => {
            if (!vivo) return
            imgs[nomeArq] = im
            ultimo = -1
          })
          .catch(() => {})
          .finally(pronto)
      })

    const limpar = (g) => {
      g.setTransform(dpr, 0, 0, dpr, 0, 0)
      g.globalCompositeOperation = 'source-over'
      g.globalAlpha = 1
      g.clearRect(0, 0, larg, alt)
    }

    const inteira = (g, im, alfa = 1, somar = false) => {
      const { k, x0, y0 } = caixa
      g.globalCompositeOperation = somar ? 'lighter' : 'source-over'
      g.globalAlpha = alfa
      g.drawImage(im, x0, y0, info.largura * k, info.altura * k)
    }

    // ---------- modo tampa ----------
    const caminho = info.caminho
    const noCaminho = (u) => {
      const p = Math.min(1, Math.max(0, u)) * (caminho.u.length - 1)
      const j = Math.min(caminho.u.length - 2, Math.floor(p))
      const t = p - j
      const l = (arr) => arr[j] + (arr[j + 1] - arr[j]) * t
      return { x: l(caminho.x), y: l(caminho.y), a: l(caminho.a) }
    }

    // um recorte da tampa colocado no ponto u do caminho (gira em volta do centro da tampa)
    const recorte = (g, i, pos, alfa, somar) => {
      const s = tampas[i]
      const im = imgs[`t${String(i).padStart(2, '0')}`]
      if (!im) return false
      const { k, x0, y0 } = caixa
      g.save()
      g.globalCompositeOperation = somar ? 'lighter' : 'source-over'
      g.globalAlpha = alfa
      g.translate(x0 + pos.x * k, y0 + pos.y * k)
      g.rotate(((pos.a - s.a) * Math.PI) / 180)
      g.drawImage(im, (s.ox - s.x) * k, (s.oy - s.y) * k, s.w * k, s.h * k)
      g.restore()
      return true
    }

    // recorte mais perto disponível (enquanto os outros ainda chegam)
    const indicePerto = (u) => {
      let melhor = -1
      let d = 9
      tampas.forEach((s, i) => {
        if (imgs[`t${String(i).padStart(2, '0')}`] && Math.abs(s.u - u) < d) {
          d = Math.abs(s.u - u)
          melhor = i
        }
      })
      return melhor
    }

    const desenharTampa = (u) => {
      const ini = imgs.inicio
      const fim = imgs.fim
      const sem = imgs.sem
      limpar(ctx)
      if (!ini) return false
      if (u <= 0.0005 || !sem) return inteira(ctx, u > 0.5 && fim ? fim : ini), true
      if (u >= 0.9995 && fim) return inteira(ctx, fim), true

      // montagem: frasco sem tampa + tampa no ponto exato do caminho
      limpar(actx)
      inteira(actx, sem)
      const pos = noCaminho(u)
      let i = tampas.findIndex((s, j) => j < tampas.length - 1 && u <= tampas[j + 1].u)
      if (i < 0) i = tampas.length - 2
      const a = tampas[i]
      const b = tampas[i + 1]
      const t = Math.min(1, Math.max(0, (u - a.u) / (b.u - a.u || 1)))
      const temA = imgs[`t${String(i).padStart(2, '0')}`]
      const temB = imgs[`t${String(i + 1).padStart(2, '0')}`]
      if (temA && temB) {
        // as duas aparências da tampa misturadas NO MESMO LUGAR: (1 - t)·A + t·B, sem ficar transparente
        limpar(mctx)
        recorte(mctx, i, pos, 1 - t, false)
        recorte(mctx, i + 1, pos, t, true)
        actx.setTransform(1, 0, 0, 1, 0, 0)
        actx.globalCompositeOperation = 'source-over'
        actx.globalAlpha = 1
        actx.drawImage(mix, 0, 0)
      } else {
        const j = indicePerto(u)
        if (j < 0) return inteira(ctx, ini), false
        recorte(actx, j, pos, 1, false)
      }

      // entradas suaves: tampa encaixada no começo, tampa pousada (com reflexo e sombra) no fim
      const wIni = 1 - Math.min(1, u / 0.02)
      const wFim = fim ? Math.max(0, (u - 0.965) / 0.035) : 0
      const outra = wIni > 0 ? ini : wFim > 0 ? fim : null
      const w = wIni > 0 ? wIni : wFim
      ctx.setTransform(1, 0, 0, 1, 0, 0)
      ctx.globalCompositeOperation = 'source-over'
      ctx.globalAlpha = outra ? 1 - w : 1
      ctx.drawImage(aux, 0, 0)
      if (outra) {
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
        inteira(ctx, outra, w, true)
      }
      return true
    }

    // ---------- modo antigo (um quadro inteiro por posição) ----------
    const nomeQ = (i) => `q${String(i).padStart(2, '0')}`
    const perto = (i) => {
      for (let d = 0; d < n; d++) {
        if (imgs[nomeQ(i - d)]) return imgs[nomeQ(i - d)]
        if (imgs[nomeQ(i + d)]) return imgs[nomeQ(i + d)]
      }
      return null
    }
    const desenharQuadros = (u) => {
      const f = u * (n - 1)
      const a = Math.floor(f)
      const t = f - a
      const A = perto(a)
      if (!A) return false
      const B = t > 0.01 && imgs[nomeQ(a)] && imgs[nomeQ(a + 1)]
      limpar(ctx)
      if (B) {
        inteira(ctx, A, 1 - t)
        inteira(ctx, imgs[nomeQ(a + 1)], t, true)
      } else inteira(ctx, A)
      return A === imgs[nomeQ(a)]
    }

    const desenhar = () => {
      if (!caixa) return
      const u = posicaoTampa(rolagem.s)
      if (Math.abs(u - ultimo) < 0.0002) return
      const completo = modoTampa ? desenharTampa(u) : desenharQuadros(u)
      ultimo = completo ? u : -1
    }

    // ordem de download: a imagem inicial primeiro (aparece na hora), depois o resto aos poucos
    let ordem
    if (modoTampa) {
      ordem = ['inicio', 'sem', 'fim', ...tampas.map((_, i) => `t${String(i).padStart(2, '0')}`)]
    } else {
      const idx = [0, n - 1]
      const fila = [[0, n - 1]]
      while (fila.length) {
        const [a, b] = fila.shift()
        if (b - a < 2) continue
        const m = (a + b) >> 1
        idx.push(m)
        fila.push([a, m], [m, b])
      }
      ordem = idx.map(nomeQ)
    }
    ;(async () => {
      await carregar(ordem[0])
      for (let i = 1; i < ordem.length && vivo; i += 3) {
        await Promise.all(ordem.slice(i, i + 3).map(carregar))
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
