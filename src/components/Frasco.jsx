import { useMemo, useRef } from 'react'
import * as THREE from 'three'
import { useFrame } from '@react-three/fiber'
import { useGLTF } from '@react-three/drei'
import { FRASCOS } from '../frascos.js'

// Os modelos vêm do Blender em tamanho real (metros), cada um com uma altura.
// Todos são ajustados para ALTURA unidades na cena, com a base em BASE_Y.
const ALTURA = 2.6
const BASE_Y = -1.3

export default function Frasco({ url }) {
  const { scene } = useGLTF(url)
  const grupo = useRef()

  // mede o modelo uma vez: escala para a altura padrão e centraliza no eixo
  const { escala, centro } = useMemo(() => {
    const caixa = new THREE.Box3().setFromObject(scene)
    const tam = caixa.getSize(new THREE.Vector3())
    const c = caixa.getCenter(new THREE.Vector3())
    return { escala: ALTURA / tam.y, centro: [-c.x, -caixa.min.y, -c.z] }
  }, [scene])

  // Balança devagar de um lado para o outro, mostrando mais a frente do frasco
  useFrame((state) => {
    grupo.current.rotation.y = Math.sin(state.clock.elapsedTime * 0.5) * 0.45
  })

  return (
    <group ref={grupo} position={[0, BASE_Y, 0]} scale={escala}>
      <primitive object={scene} position={centro} />
    </group>
  )
}

// baixa todos os frascos em segundo plano, para a troca ser imediata
FRASCOS.forEach((f) => useGLTF.preload(f.url))
