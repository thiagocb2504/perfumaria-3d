import PaginaCheckout from './PaginaCheckout.jsx'
import PaginaConta from './PaginaConta.jsx'
import PaginaLoja from './PaginaLoja.jsx'
import PaginaPagamento from './PaginaPagamento.jsx'
import PaginaPainel from './PaginaPainel.jsx'
import PaginaPedido from './PaginaPedido.jsx'
import PaginaPerfume from './PaginaPerfume.jsx'
import './loja.css'

// Todas as telas da loja num pacote só, baixado quando a pessoa entra nela.
export default function Loja({ rota }) {
  switch (rota.pagina) {
    case 'perfume':
      return <PaginaPerfume slug={rota.slug} />
    case 'checkout':
      return <PaginaCheckout />
    case 'pagamento':
      return <PaginaPagamento id={rota.slug} />
    case 'pedido':
      return <PaginaPedido id={rota.slug} />
    case 'conta':
      return <PaginaConta />
    case 'painel':
      return <PaginaPainel />
    default:
      return <PaginaLoja consulta={rota.consulta} />
  }
}
