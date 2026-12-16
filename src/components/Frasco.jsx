import { useMemo, useRef } from 'react'
import * as THREE from 'three'
import { useFrame } from '@react-three/fiber'
import { useGLTF } from '@react-three/drei'
import { rolagem as rolagemAbertura } from '../rolagem.js'
import Borrifada from './Borrifada.jsx'

// Os modelos vêm do Blender em tamanho real (metros), cada um com uma altura.
// Todos são ajustados para ALTURA unidades na cena, com a base em BASE_Y.
const ALTURA = 2.6
const BASE_Y = -1.3

// Sequência da abertura, em "segundos" de rolagem (fase 5: o "s" vem da rolagem da página, via GSAP).
export const SEQUENCIA = {
  duracao: 9.9,
  desloca: [0.2, 2.2], // frasco vai para a direita, abrindo espaço para o texto à esquerda
  tampaSobe: [0.8, 1.8], // tampa desencaixa e sobe
  tampaLado: [1.6, 2.6], // tampa vai para o lado
  inclina: [2.4, 3.2], // frasco vai para a diagonal
  disparos: [3.5, 4.9], // duas apertadas no bico
  volta: [7.4, 8.2], // frasco volta a ficar em pé
  tampaVolta: [8.0, 8.8], // tampa volta para o lado de cima
  tampaEncaixa: [8.8, 9.6], // tampa encaixa
}
const INCLINACAO = 0 // frasco em pé (Thiago preferiu sem inclinar); o jato sai reto e cai com a gravidade
const DESLOCAMENTO = 1.5 // unidades da cena para a direita
const SUBIDA_TAMPA = 0.03 // metros (modelo em tamanho real): o bastante para a tampa passar do bico

// 0 -> 1 suave entre a e b
function rampa(s, [a, b]) {
  const x = Math.min(1, Math.max(0, (s - a) / (b - a)))
  return x * x * (3 - 2 * x)
}

/** Mede o modelo no espaço dele: caixa para escalar e centralizar. */
function medir(scene) {
  scene.updateMatrixWorld(true)
  const inversa = scene.matrixWorld.clone().invert()
  const medirCaixa = (raiz) => {
    const caixa = new THREE.Box3()
    const v = new THREE.Vector3()
    const m = new THREE.Matrix4()
    raiz.traverse((o) => {
      if (!o.isMesh) return
      m.multiplyMatrices(inversa, o.matrixWorld)
      const pos = o.geometry.attributes.position
      for (let i = 0; i < pos.count; i++) caixa.expandByPoint(v.fromBufferAttribute(pos, i).applyMatrix4(m))
    })
    return caixa
  }
  const caixa = medirCaixa(scene)
  const centro = caixa.getCenter(new THREE.Vector3())
  const alt = caixa.max.y - caixa.min.y
  return {
    escala: ALTURA / alt,
    alt,
    largura: caixa.max.x - caixa.min.x,
    centro: [-centro.x, -caixa.min.y, -centro.z],
  }
}

/**
 * url, corNevoa: frasco e cor da borrifada.
 * rolagem: objeto { s } atualizado pela rolagem (abertura ou seção da marca).
 * deslocamento: quanto o frasco anda para a direita no começo da sequência (só na abertura).
 * posicao: [x, y] do frasco dentro da janela 3D.
 */
export default function Frasco({ url, corNevoa, rolagem = rolagemAbertura, deslocamento = DESLOCAMENTO, posicao = [0, 0], gotas, afastaTampa = 0.95, tamanho = 1, jatoY = 0 }) {
  const { scene } = useGLTF(url)

  // cópia própria (a tampa é tirada do frasco e anda sozinha)
  const { modelo, tampa, bocal, base } = useMemo(() => {
    const modelo = scene.clone(true)
    const tampa = modelo.getObjectByName('Tampa')
    const bocal = modelo.getObjectByName('Bocal')
    return { modelo, tampa, bocal, base: tampa ? tampa.position.clone() : null }
  }, [scene])
  const m = useMemo(() => medir(modelo), [modelo])
  if (tampa && tampa.parent === modelo) modelo.remove(tampa)

  const balanco = useRef()
  const pivo = useRef()
  const controle = useRef({ origem: new THREE.Vector3(), direcao: new THREE.Vector3(-1, 0, 0), disparos: [-100, -100] })
  const anterior = useRef(null)
  const q = useMemo(() => new THREE.Quaternion(), [])

  const pivoY = m.alt * 0.45 // o frasco gira em volta do meio (como na mão)

  useFrame((state) => {
    const relogio = state.clock.elapsedTime
    const s = rolagem.s
    const S = SEQUENCIA

    balanco.current.position.x = deslocamento * rampa(s, S.desloca)

    // fora da sequência o frasco balança de leve; durante ela fica de frente
    const emCena = rampa(s, [0.2, 0.8]) * (1 - rampa(s, [9.3, 9.9]))
    balanco.current.rotation.y = Math.sin(relogio * 0.5) * 0.35 * (1 - emCena)

    // frasco na diagonal
    const inc = rampa(s, S.inclina) * (1 - rampa(s, S.volta))
    pivo.current.rotation.z = INCLINACAO * inc

    // tampa: sobe, vai para a direita e gira um pouco; depois faz o caminho de volta
    if (tampa) {
      const sobe = rampa(s, S.tampaSobe) * (1 - rampa(s, S.tampaEncaixa))
      const lado = rampa(s, S.tampaLado) * (1 - rampa(s, S.tampaVolta))
      tampa.position.set(
        base.x + m.centro[0] + lado * m.largura * afastaTampa,
        base.y + m.centro[1] + sobe * SUBIDA_TAMPA - lado * m.alt * 0.42,
        base.z + m.centro[2],
      )
      tampa.rotation.z = -0.35 * lado
    }

    // bico: posição e direção do jato no mundo (o furo aponta para -X do frasco)
    if (bocal) {
      bocal.getWorldPosition(controle.current.origem)
      bocal.getWorldQuaternion(q)
      controle.current.direcao.set(-1, jatoY, 0.12).applyQuaternion(q).normalize()
    }
    // registra cada apertada quando a sequência passa pelo instante dela
    // (só rolando para baixo; ao trocar de marca no meio da página não dispara sozinho)
    if (anterior.current !== null) {
      S.disparos.forEach((d, i) => {
        if (anterior.current < d && s >= d) controle.current.disparos[i] = relogio
      })
    }
    anterior.current = s
  })

  return (
    <>
    <group position={[posicao[0], posicao[1], 0]}>
      <group ref={balanco} position={[0, BASE_Y * tamanho, 0]} scale={m.escala * tamanho}>
        <group ref={pivo} position={[0, pivoY, 0]}>
          <group position={[0, -pivoY, 0]}>
            <primitive object={modelo} position={m.centro} />
          </group>
        </group>
        {tampa && <primitive object={tampa} />}
      </group>
    </group>
    {/* fora do grupo do frasco: as gotículas já são calculadas na posição do mundo */}
    {bocal && <Borrifada cor={corNevoa} controle={controle} quantidade={gotas} />}
    </>
  )
}

