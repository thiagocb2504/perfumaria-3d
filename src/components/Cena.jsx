import { useRef } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import {
  ContactShadows,
  Environment,
  Lightformer,
  OrbitControls,
} from '@react-three/drei'

// Objeto de teste: um "frasco" simples feito de formas básicas.
// Na fase 3 ele será trocado pelo modelo GLB de verdade.
function FrascoTeste() {
  const grupo = useRef()

  // Gira devagar; delta = tempo desde o último quadro (mesma velocidade em qualquer tela)
  useFrame((_, delta) => {
    grupo.current.rotation.y += delta * 0.3
  })

  return (
    <group ref={grupo} position={[0, -0.3, 0]}>
      {/* Corpo de vidro */}
      <mesh position={[0, 0, 0]}>
        <cylinderGeometry args={[0.7, 0.7, 1.6, 64]} />
        <meshPhysicalMaterial
          color="#e8d5b5"
          transmission={0.9}
          roughness={0.08}
          thickness={0.6}
          ior={1.5}
        />
      </mesh>
      {/* Gargalo */}
      <mesh position={[0, 0.95, 0]}>
        <cylinderGeometry args={[0.18, 0.18, 0.3, 32]} />
        <meshStandardMaterial color="#c9a96e" metalness={1} roughness={0.25} />
      </mesh>
      {/* Tampa dourada */}
      <mesh position={[0, 1.35, 0]}>
        <cylinderGeometry args={[0.38, 0.38, 0.5, 64]} />
        <meshStandardMaterial color="#c9a96e" metalness={1} roughness={0.2} />
      </mesh>
    </group>
  )
}

export default function Cena() {
  return (
    <Canvas
      dpr={[1, 2]}
      camera={{ position: [0, 0.4, 7], fov: 40 }}
    >
      <color attach="background" args={['#14110f']} />

      {/* Luzes: ambiente suave + luz principal + luz de contorno */}
      <ambientLight intensity={0.3} />
      <directionalLight position={[3, 4, 3]} intensity={2} />
      <directionalLight position={[-4, 2, -3]} intensity={1} color="#c9a96e" />

      {/* Reflexos: painéis de luz gerados no próprio código (sem baixar HDR) */}
      <Environment resolution={256}>
        <Lightformer form="rect" intensity={3} position={[0, 3, 4]} scale={[6, 2, 1]} />
        <Lightformer form="rect" intensity={2} position={[-4, 1, 0]} rotation-y={Math.PI / 2} scale={[4, 4, 1]} />
        <Lightformer form="rect" intensity={1.5} color="#c9a96e" position={[4, 1, -2]} rotation-y={-Math.PI / 2} scale={[4, 4, 1]} />
      </Environment>

      <FrascoTeste />

      {/* Sombra suave no "chão" */}
      <ContactShadows position={[0, -1.15, 0]} opacity={0.5} scale={6} blur={2.4} far={2} />

      {/* Arrastar com o mouse gira a cena; zoom desligado para não brigar com a rolagem */}
      <OrbitControls makeDefault enableZoom={false} enablePan={false} target={[0, 0.1, 0]} />
    </Canvas>
  )
}
