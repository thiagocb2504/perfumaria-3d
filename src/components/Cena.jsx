import { Suspense } from 'react'
import { Canvas } from '@react-three/fiber'
import {
  ContactShadows,
  Environment,
  Lightformer,
  OrbitControls,
} from '@react-three/drei'
import Frasco from './Frasco.jsx'

export default function Cena({ frasco }) {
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
      {/* Estúdio de foto de produto: metal e vidro "vivem" de reflexo */}
      <Environment resolution={512} environmentIntensity={1.4}>
        {/* fundo claro e quente: dá cor ao vidro e ao ouro */}
        <color attach="background" args={['#3a2f24']} />
        {/* softbox grande em cima */}
        <Lightformer form="rect" intensity={4} position={[0, 5, 1]} rotation-x={Math.PI / 2} scale={[8, 4, 1]} />
        {/* faixas verticais nas laterais: desenham o contorno da tampa e do vidro */}
        <Lightformer form="rect" intensity={5} position={[-4, 0.5, 1]} rotation-y={Math.PI / 2} scale={[1.2, 6, 1]} />
        <Lightformer form="rect" intensity={3} position={[4, 0.5, 1]} rotation-y={-Math.PI / 2} scale={[1.2, 6, 1]} />
        {/* luz de frente suave, atrás da câmera */}
        <Lightformer form="rect" intensity={1.5} position={[0, 0.5, 6]} scale={[10, 4, 1]} />
        {/* contraluz dourada */}
        <Lightformer form="rect" intensity={2} color="#e8c48a" position={[0, 1, -5]} scale={[8, 5, 1]} />
      </Environment>

      {/* Frasco 3D modelado no Blender (fase 3) */}
      <Suspense fallback={null}>
        <Frasco key={frasco.id} url={frasco.url} corNevoa={frasco.cor_nevoa} />
      </Suspense>

      {/* Sombra suave no "chão" */}
      <ContactShadows position={[0, -1.3, 0]} opacity={0.5} scale={6} blur={2.4} far={2} />

      {/* Arrastar com o mouse gira a cena; zoom desligado para não brigar com a rolagem */}
      <OrbitControls makeDefault enableZoom={false} enablePan={false} target={[0, -0.05, 0]} />
    </Canvas>
  )
}
