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

interface ArchitectureNodeData {
  name: string
  layer: string
  color: string
  file: string
  description: string
}

const NODES: ArchitectureNodeData[] = [
  {
    name: 'Frontend (React)',
    layer: 'Frontend',
    color: 'frontend',
    file: 'frontend/src/components/*.tsx, frontend/src/api/*.ts',
    description:
      'React-componenten tonen de UI en verwerken gebruikersacties. De typed API-clients in frontend/src/api/*.ts roepen de FastAPI-endpoints aan over HTTP en zetten de JSON-respons om naar TypeScript-types.',
  },
  {
    name: 'API (FastAPI)',
    layer: 'API-laag',
    color: 'api',
    file: 'backend/app/api/main.py, backend/app/api/routers/*.py',
    description:
      'main.py registreert de routers (health, customers, chat, settings). Elke router is een dunne HTTP-laag die alleen Core-services aanroept en geen eigen businesslogica bevat.',
  },
  {
    name: 'MCP server',
    layer: 'MCP-laag',
    color: 'mcp',
    file: 'backend/app/mcp/server.py',
    description:
      'Aparte MCP-server (poort 8001) die dezelfde Core-services aanroept als de API — nooit de API zelf — zodat een AI-agent dezelfde functionaliteit krijgt als de webapp (search_customers, customer_detail, ask_question, agent-instructie en voorbeeldvragen beheren).',
  },
  {
    name: 'Core services',
    layer: 'Core',
    color: 'services',
    file: 'backend/app/core/services/*.py',
    description:
      'Businesslogica: customer_service, chat_agent_service, settings_service. De enige laag die zowel door de API als door de MCP-server wordt aangeroepen.',
  },
  {
    name: 'Core componenten',
    layer: 'Core',
    color: 'components',
    file: 'backend/app/core/components/*.py',
    description:
      'Herbruikbare bouwstenen voor de chat-agent: ai_provider.py (LLM-aanroepen), metadata_lookup.py (tabel-/kolommetadata), sql_safety.py (valideert door de agent gegenereerde SQL vóór uitvoering).',
  },
  {
    name: 'Core repository',
    layer: 'Core',
    color: 'repository',
    file: 'backend/app/core/repository/*.py',
    description:
      'Data-access laag: customer_repository, chat_repository, settings_repository. Enige laag die rechtstreeks met SQLAlchemy ORM-sessions werkt en queries bouwt.',
  },
  {
    name: 'Core models (ORM)',
    layer: 'Core',
    color: 'models',
    file: 'backend/app/core/models/*.py',
    description:
      'SQLAlchemy-modellen die de databasetabellen definiëren (customer, contract, connection, reading, tariff, invoice, interaction, ...).',
  },
  {
    name: 'MySQL database',
    layer: 'Database',
    color: 'database',
    file: 'backend/app/core/db.py',
    description:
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

const NODE_WIDTH = 230
const NODE_HEIGHT = 108

function ArchitectureNode({ data }: NodeProps<ArchitectureNodeData>) {
  return (
    <div className={`architectuur-node architectuur-node-${data.color}`}>
      <Handle type="target" position={Position.Top} />
      <div className="architectuur-node-header">{data.name}</div>
      <div className="architectuur-node-laag">{data.layer}</div>
      <div className="architectuur-node-bestand">{data.file}</div>
      <Handle type="source" position={Position.Bottom} />
    </div>
  )
}

const nodeTypes = { architecture: ArchitectureNode }

function buildGraph(): { nodes: Node<ArchitectureNodeData>[]; edges: Edge[] } {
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

  const graph = new dagre.graphlib.Graph()
  graph.setDefaultEdgeLabel(() => ({}))
  graph.setGraph({ rankdir: 'TB', nodesep: 60, ranksep: 70 })

  for (const node of NODES) {
    graph.setNode(node.name, { width: NODE_WIDTH, height: NODE_HEIGHT })
  }
  for (const edge of EDGES) {
    graph.setEdge(edge.source, edge.target)
  }
  for (const [from, to] of LAYOUT_ONLY_EDGES) {
    graph.setEdge(from, to)
  }
  dagre.layout(graph)

  const nodes: Node<ArchitectureNodeData>[] = NODES.map((node) => {
    const { x, y } = graph.node(node.name)
    return {
      id: node.name,
      type: 'architecture',
      position: { x: x - NODE_WIDTH / 2, y: y - NODE_HEIGHT / 2 },
      data: node,
      draggable: true,
    }
  })

  return { nodes, edges }
}

function ArchitectureOverview() {
  const graph = useMemo(() => buildGraph(), [])
  const [nodes, setNodes, onNodesChange] = useNodesState(graph.nodes)
  const [selected, setSelected] = useState<ArchitectureNodeData | null>(null)

  useEffect(() => {
    setNodes(graph.nodes)
  }, [graph.nodes, setNodes])

  return (
    <div className="datamodel-erd-layout">
      <div className="datamodel-erd-canvas">
        <ReactFlow
          nodes={nodes}
          edges={graph.edges}
          nodeTypes={nodeTypes}
          onNodesChange={onNodesChange}
          onNodeClick={(_, node) => setSelected(node.data as ArchitectureNodeData)}
          nodesDraggable
          fitView
          proOptions={{ hideAttribution: true }}
        >
          <Background gap={16} color="#e1ebf8" />
          <Controls showInteractive={false} />
        </ReactFlow>
      </div>

      {selected ? (
        <div className="datamodel-detail-paneel">
          <div className="datamodel-detail-kop">
            <h3>{selected.name}</h3>
            <button
              type="button"
              className="datamodel-detail-sluit"
              onClick={() => setSelected(null)}
              aria-label="Sluit laagoverzicht"
            >
              &times;
            </button>
          </div>
          <p className="datamodel-doel">{selected.description}</p>
          <p className="architectuur-detail-bestand">{selected.file}</p>
        </div>
      ) : (
        <p className="datamodel-erd-hint">Klik op een laag voor de volledige beschrijving.</p>
      )}
    </div>
  )
}

export default ArchitectureOverview
