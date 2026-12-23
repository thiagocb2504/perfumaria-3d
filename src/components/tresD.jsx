import { Component } from 'react'

// Sem WebGL (aceleração gráfica desligada, navegador antigo) o site segue inteiro, só sem a borrifada em 3D.
// O three.js usa a versão 2; o resultado é guardado porque criar um contexto custa caro.
let tem
export function temWebGL() {
  if (tem === undefined) {
    const gl = document.createElement('canvas').getContext('webgl2')
    tem = Boolean(gl)
    gl?.getExtension('WEBGL_lose_context')?.loseContext()
  }
  return tem
}

// Se o 3D falhar mesmo assim (placa de vídeo recusou, pacote não baixou), some só ele, e não a página.
export class SeFalhar extends Component {
  state = { falhou: false }

  static getDerivedStateFromError() {
    return { falhou: true }
  }

  render() {
    return this.state.falhou ? null : this.props.children
  }
}
