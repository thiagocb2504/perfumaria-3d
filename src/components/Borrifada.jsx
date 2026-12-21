import { useMemo, useRef } from 'react'
import * as THREE from 'three'
import { useFrame, useThree } from '@react-three/fiber'

// Borrifada de perfume: gotículas de líquido que saem do furo do bico.
// Cada gotícula é lançada no cone do jato, freia no ar (arrasto) e cai com a gravidade.
// Todo o movimento é calculado na placa de vídeo (shader); o JavaScript só passa o tempo,
// a posição do bico, a direção do jato e o instante de cada borrifada (até 2 seguidas).
const QUANTIDADE = 14000
export const DURACAO_JATO = 0.45 // segundos de cada apertada no bico

// forma do jato: abertura do cone, velocidade e freio do ar (multiplicadores), gravidade,
// tamanho das gotículas (multiplicador) e fração de gotas maiores
const JATO_PADRAO = { abertura: 0.2, velocidade: 1, freio: 1, gravidade: 1.1, tamanho: 1, grandes: 0.07 }

const vertexShader = /* glsl */ `
  uniform float uTempo;
  uniform vec3 uOrigem;
  uniform vec3 uDirecao;
  uniform vec2 uDisparos;  // início de cada borrifada (tempo do relógio)
  uniform float uPixels;   // pixels por unidade a 1 unidade da câmera
  uniform float uAbertura;
  uniform float uVelocidade;
  uniform float uFreio;
  uniform float uGravidade;
  uniform float uTamanho;
  uniform float uGrandes;
  attribute vec4 aSorteio; // 4 números aleatórios por gotícula
  attribute float aFase;
  varying float vAlfa;

  const float JATO = ${DURACAO_JATO.toFixed(2)};

  // quanto já passou da borrifada em que a gotícula saiu (-1 = não saiu em nenhuma)
  float noJato(float saida, float disparo) {
    float d = saida - disparo;
    return (d >= 0.0 && d < JATO) ? d / JATO : -1.0;
  }

  void main() {
    float grande = step(1.0 - uGrandes, aSorteio.w); // algumas gotas maiores
    float vida = mix(1.3, 2.1, aSorteio.x);
    float t = mod(uTempo + aFase * vida, vida);     // idade da gotícula
    float saida = uTempo - t;                       // quando saiu do bico
    float j = max(noJato(saida, uDisparos.x), noJato(saida, uDisparos.y));
    float ativa = step(0.0, j);

    // cone do jato em volta da direção
    vec3 lado = normalize(cross(uDirecao, vec3(0.0, 0.0, 1.0)));
    vec3 frente = normalize(cross(lado, uDirecao));
    float ang = aSorteio.z * 6.2832;
    float abre = uAbertura * sqrt(aSorteio.y);
    vec3 dir = normalize(uDirecao + (lado * cos(ang) + frente * sin(ang)) * abre);

    // velocidade cai no fim da apertada (pressão acabando)
    float v = mix(3.8, 6.2, fract(aSorteio.y * 7.31)) * mix(1.0, 0.55, j * j) * uVelocidade;
    float k = mix(2.3, 1.1, grande) * uFreio;       // gotas grandes freiam menos
    float g = uGravidade;
    float e = 1.0 - exp(-k * t);
    vec3 p = uOrigem + dir * v * e / k;
    p.y += -g / k * t + g / (k * k) * e;            // gravidade com arrasto

    vec4 mv = modelViewMatrix * vec4(p, 1.0);
    gl_Position = projectionMatrix * mv;
    float tamanho = (mix(0.008, 0.020, aSorteio.w) + grande * 0.020) * uTamanho;
    float longe = max(-mv.z, 0.05);
    gl_PointSize = max(1.5, tamanho * uPixels / longe) * ativa;

    float fim = 1.0 - smoothstep(0.55, 1.0, t / vida); // evapora no fim
    vAlfa = ativa * smoothstep(0.0, 0.04, t) * fim * mix(0.75, 1.0, grande);
    vAlfa *= smoothstep(0.6, 2.2, longe);           // some antes de encostar em quem olha
  }
`

const fragmentShader = /* glsl */ `
  uniform vec3 uCor;
  varying float vAlfa;

  void main() {
    // gotícula = esferinha de líquido: borda mais forte, reflexo de luz e um pouco da cor do perfume
    vec2 c = gl_PointCoord * 2.0 - 1.0;
    float r2 = dot(c, c);
    if (r2 > 1.0 || vAlfa <= 0.0) discard;
    vec3 n = vec3(c.x, -c.y, sqrt(1.0 - r2));
    vec3 luz = normalize(vec3(-0.45, 0.65, 0.6));
    float difusa = 0.35 + 0.65 * max(dot(n, luz), 0.0);
    float brilho = pow(max(dot(reflect(-luz, n), vec3(0.0, 0.0, 1.0)), 0.0), 18.0);
    float borda = pow(1.0 - n.z, 1.5);
    vec3 cor = uCor * (0.45 * difusa + 0.55 * borda) + vec3(1.0) * brilho * 1.3;
    float alfa = vAlfa * clamp(0.35 + 0.65 * borda + brilho, 0.0, 1.0) * (1.0 - smoothstep(0.75, 1.0, r2));
    gl_FragColor = vec4(cor, alfa);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`

/**
 * controle (ref): { origem: Vector3, direcao: Vector3, disparos: [t1, t2] } — atualizado a cada quadro pelo Frasco.
 */
export default function Borrifada({ cor, controle, quantidade = QUANTIDADE, jato }) {
  const material = useRef()
  const { size, camera, gl } = useThree()

  const geometria = useMemo(() => {
    const g = new THREE.BufferGeometry()
    const sorteio = new Float32Array(quantidade * 4)
    const fase = new Float32Array(quantidade)
    for (let i = 0; i < quantidade; i++) {
      for (let j = 0; j < 4; j++) sorteio[i * 4 + j] = Math.random()
      fase[i] = Math.random()
    }
    // a posição real vem do shader; este atributo só define quantos pontos desenhar
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(quantidade * 3), 3))
    g.setAttribute('aSorteio', new THREE.BufferAttribute(sorteio, 4))
    g.setAttribute('aFase', new THREE.BufferAttribute(fase, 1))
    return g
  }, [quantidade])

  const uniforms = useMemo(
    () => ({
      uTempo: { value: 0 },
      uOrigem: { value: new THREE.Vector3() },
      uDirecao: { value: new THREE.Vector3(-1, 0, 0) },
      uDisparos: { value: new THREE.Vector2(-100, -100) },
      uPixels: { value: 1 },
      uCor: { value: new THREE.Color() },
      uAbertura: { value: 0 },
      uVelocidade: { value: 0 },
      uFreio: { value: 0 },
      uGravidade: { value: 0 },
      uTamanho: { value: 0 },
      uGrandes: { value: 0 },
    }),
    [],
  )
  uniforms.uCor.value.set(cor)
  const forma = { ...JATO_PADRAO, ...jato }
  uniforms.uAbertura.value = forma.abertura
  uniforms.uVelocidade.value = forma.velocidade
  uniforms.uFreio.value = forma.freio
  uniforms.uGravidade.value = forma.gravidade
  uniforms.uTamanho.value = forma.tamanho
  uniforms.uGrandes.value = forma.grandes
  uniforms.uPixels.value = (size.height * gl.getPixelRatio()) / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2))

  useFrame((state) => {
    const u = material.current.uniforms
    u.uTempo.value = state.clock.elapsedTime
    u.uOrigem.value.copy(controle.current.origem)
    u.uDirecao.value.copy(controle.current.direcao)
    u.uDisparos.value.set(controle.current.disparos[0], controle.current.disparos[1])
  })

  return (
    <points geometry={geometria} frustumCulled={false}>
      <shaderMaterial
        ref={material}
        uniforms={uniforms}
        vertexShader={vertexShader}
        fragmentShader={fragmentShader}
        transparent
        depthWrite={false}
      />
    </points>
  )
}
