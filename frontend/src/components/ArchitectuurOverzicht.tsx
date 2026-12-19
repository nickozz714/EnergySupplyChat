import { useEffect, useMemo, useState } from 'react'
import dagre from 'dagre'
import ReactFlow, {
  Background,
  Controls,
  Handle,
  Position,
  useNodesState,
  type Edge,
  type Node,
  type NodeProps,
} from 'reactflow'
import 'reactflow/dist/style.css'

interface ArchitectuurNodeData {
  naam: string
  laag: string
  kleur: string
  bestand: string
  beschrijving: string
}

const NODES: ArchitectuurNodeData[] = [
  {
    naam: 'Frontend (React)',
    laag: 'Frontend',
    kleur: 'frontend',
    bestand: 'frontend/src/components/*.tsx, frontend/src/api/*.ts',
    beschrijving:
      'React-componenten tonen de UI en verwerken gebruikersacties. De typed API-clients in frontend/src/api/*.ts roepen de FastAPI-endpoints aan over HTTP en zetten de JSON-respons om naar TypeScript-types.',
  },
  {
    naam: 'API (FastAPI)',
    laag: 'API-laag',
    kleur: 'api',
    bestand: 'backend/app/api/main.py, backend/app/api/routers/*.py',
    beschrijving:
      'main.py registreert de routers (gezondheid, klanten, chat, instellingen). Elke router is een dunne HTTP-laag die alleen Core-services aanroept en geen eigen businesslogica bevat.',
  },
  {
    naam: 'MCP server',
    laag: 'MCP-laag',
    kleur: 'mcp',
    bestand: 'backend/app/mcp/server.py',
    beschrijving:
      'Aparte MCP-server (poort 8001) die dezelfde Core-services aanroept als de API — nooit de API zelf — zodat een AI-agent dezelfde functionaliteit krijgt als de webapp (zoek_klanten, klant_detail, stel_vraag, agentinstructie en voorbeeldvragen beheren).',
  },
  {
    naam: 'Core services',
    laag: 'Core',
    kleur: 'services',
    bestand: 'backend/app/core/services/*.py',
    beschrijving:
      'Businesslogica: klant_service, chat_agent_service, instellingen_service. De enige laag die zowel door de API als door de MCP-server wordt aangeroepen.',
  },
  {
    naam: 'Core componenten',
    laag: 'Core',
    kleur: 'components',
    bestand: 'backend/app/core/components/*.py',
    beschrijving:
      'Herbruikbare bouwstenen voor de chat-agent: ai_provider.py (LLM-aanroepen), metadata_opzoeker.py (tabel-/kolommetadata), sql_veiligheid.py (valideert door de agent gegenereerde SQL vóór uitvoering).',
  },
  {
    naam: 'Core repository',
    laag: 'Core',
    kleur: 'repository',
    bestand: 'backend/app/core/repository/*.py',
    beschrijving:
      'Data-access laag: klant_repository, chat_repository, instellingen_repository. Enige laag die rechtstreeks met SQLAlchemy ORM-sessions werkt en queries bouwt.',
  },
  {
    naam: 'Core models (ORM)',
    laag: 'Core',
    kleur: 'models',
    bestand: 'backend/app/core/models/*.py',
    beschrijving:
      'SQLAlchemy-modellen die de databasetabellen definiëren (klant, contract, aansluiting, meting, tarief, factuur, contactmoment, ...).',
  },
  {
    naam: 'MySQL database',
    laag: 'Database',
    kleur: 'database',
    bestand: 'backend/app/core/db.py',
    beschrijving:
      'Twee engines: SessionLocal (lees/schrijf) voor de normale flow, en ReadOnlySessionLocal (hard "SET SESSION TRANSACTION READ ONLY") specifiek voor de door de chat-agent gegenereerde SQL, met een eigen rechtstreeks pad vanuit de Core-componenten.',
  },
]

const EDGES: { source: string; target: string; label?: string; dashed?: boolean }[] = [
  { source: 'Frontend (React)', target: 'API (FastAPI)', label: 'HTTP / JSON' },
  { source: 'API (FastAPI)', target: 'Core services' },
  { source: 'MCP server', target: 'Core services' },
  { source: 'Core services', target: 'Core componenten' },
  { source: 'Core services', target: 'Core repository' },
  { source: 'Core repository', target: 'Core models (ORM)' },
  { source: 'Core models (ORM)', target: 'MySQL database' },
  { source: 'Core componenten', target: 'MySQL database', label: 'read-only SQL', dashed: true },
]

const LAYOUT_ONLY_EDGES: [string, string][] = [['Frontend (React)', 'MCP server']]

const NODE_BREEDTE = 230
const NODE_HOOGTE = 108

function ArchitectuurNode({ data }: NodeProps<ArchitectuurNodeData>) {
  return (
    <div className={`architectuur-node architectuur-node-${data.kleur}`}>
      <Handle type="target" position={Position.Top} />
      <div className="architectuur-node-header">{data.naam}</div>
      <div className="architectuur-node-laag">{data.laag}</div>
      <div className="architectuur-node-bestand">{data.bestand}</div>
      <Handle type="source" position={Position.Bottom} />
    </div>
  )
}

const nodeTypes = { architectuur: ArchitectuurNode }

function bouwGraaf(): { nodes: Node<ArchitectuurNodeData>[]; edges: Edge[] } {
  const edges: Edge[] = EDGES.map((e) => ({
    id: `${e.source}->${e.target}`,
    source: e.source,
    target: e.target,
    label: e.label,
    type: 'smoothstep',
    labelStyle: { fontSize: 11, fill: '#8a8f9c' },
    style: {
      stroke: e.dashed ? '#c8463a' : '#a6c5ea',
      strokeDasharray: e.dashed ? '5 4' : undefined,
    },
  }))

  const graaf = new dagre.graphlib.Graph()
  graaf.setDefaultEdgeLabel(() => ({}))
  graaf.setGraph({ rankdir: 'TB', nodesep: 60, ranksep: 70 })

  for (const node of NODES) {
    graaf.setNode(node.naam, { width: NODE_BREEDTE, height: NODE_HOOGTE })
  }
  for (const edge of EDGES) {
    graaf.setEdge(edge.source, edge.target)
  }
  for (const [bron, doel] of LAYOUT_ONLY_EDGES) {
    graaf.setEdge(bron, doel)
  }
  dagre.layout(graaf)

  const nodes: Node<ArchitectuurNodeData>[] = NODES.map((node) => {
    const { x, y } = graaf.node(node.naam)
    return {
      id: node.naam,
      type: 'architectuur',
      position: { x: x - NODE_BREEDTE / 2, y: y - NODE_HOOGTE / 2 },
      data: node,
      draggable: true,
    }
  })

  return { nodes, edges }
}

function ArchitectuurOverzicht() {
  const graaf = useMemo(() => bouwGraaf(), [])
  const [nodes, setNodes, onNodesChange] = useNodesState(graaf.nodes)
  const [geselecteerd, setGeselecteerd] = useState<ArchitectuurNodeData | null>(null)

  useEffect(() => {
    setNodes(graaf.nodes)
  }, [graaf.nodes, setNodes])

  return (
    <div className="datamodel-erd-layout">
      <div className="datamodel-erd-canvas">
        <ReactFlow
          nodes={nodes}
          edges={graaf.edges}
          nodeTypes={nodeTypes}
          onNodesChange={onNodesChange}
          onNodeClick={(_, node) => setGeselecteerd(node.data as ArchitectuurNodeData)}
          nodesDraggable
          fitView
          proOptions={{ hideAttribution: true }}
        >
          <Background gap={16} color="#e1ebf8" />
          <Controls showInteractive={false} />
        </ReactFlow>
      </div>

      {geselecteerd ? (
        <div className="datamodel-detail-paneel">
          <div className="datamodel-detail-kop">
            <h3>{geselecteerd.naam}</h3>
            <button
              type="button"
              className="datamodel-detail-sluit"
              onClick={() => setGeselecteerd(null)}
              aria-label="Sluit laagoverzicht"
            >
              &times;
            </button>
          </div>
          <p className="datamodel-doel">{geselecteerd.beschrijving}</p>
          <p className="architectuur-detail-bestand">{geselecteerd.bestand}</p>
        </div>
      ) : (
        <p className="datamodel-erd-hint">Klik op een laag voor de volledige beschrijving.</p>
      )}
    </div>
  )
}

export default ArchitectuurOverzicht
