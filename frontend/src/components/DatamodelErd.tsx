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
import type { TableMetadata } from '../types/settings'
import ResultaatTabel from './ResultaatTabel'

const FK_PATROON = /^FK -> (\w+)\.(\w+)$/

interface TabelNodeData {
  tabel: TableMetadata
}

function TabelNode({ data }: NodeProps<TabelNodeData>) {
  const { tabel } = data
  return (
    <div className="tabel-node">
      <Handle type="target" position={Position.Top} />
      <div className="tabel-node-header">{tabel.table_name}</div>
      <ul className="tabel-node-kolommen">
        {tabel.columns.map((kolom) => (
          <li key={kolom.column_name} className="tabel-node-kolom" title={kolom.purpose ?? undefined}>
            <span className="tabel-node-kolomnaam">{kolom.column_name}</span>
            {kolom.relations === 'PK' && <span className="tabel-node-badge tabel-node-badge-pk">PK</span>}
            {kolom.relations?.startsWith('FK') && (
              <span className="tabel-node-badge tabel-node-badge-fk">FK</span>
            )}
          </li>
        ))}
      </ul>
      <Handle type="source" position={Position.Bottom} />
    </div>
  )
}

const nodeTypes = { tabel: TabelNode }

const NODE_BREEDTE = 220

function bouwGraaf(tabellen: TableMetadata[]): { nodes: Node<TabelNodeData>[]; edges: Edge[] } {
  const edges: Edge[] = []
  for (const tabel of tabellen) {
    for (const kolom of tabel.columns) {
      const match = kolom.relations?.match(FK_PATROON)
      if (match) {
        const [, doelTabel] = match
        edges.push({
          id: `${tabel.table_name}.${kolom.column_name}->${doelTabel}`,
          source: tabel.table_name,
          target: doelTabel,
          label: kolom.column_name,
          type: 'smoothstep',
          labelStyle: { fontSize: 11, fill: '#8a8f9c' },
          style: { stroke: '#a6c5ea' },
        })
      }
    }
  }

  const graaf = new dagre.graphlib.Graph()
  graaf.setDefaultEdgeLabel(() => ({}))
  graaf.setGraph({ rankdir: 'TB', nodesep: 50, ranksep: 80 })

  const hoogtePerTabel = new Map<string, number>()
  for (const tabel of tabellen) {
    const hoogte = 44 + tabel.columns.length * 22 + 12
    hoogtePerTabel.set(tabel.table_name, hoogte)
    graaf.setNode(tabel.table_name, { width: NODE_BREEDTE, height: hoogte })
  }
  for (const edge of edges) {
    graaf.setEdge(edge.source, edge.target)
  }
  dagre.layout(graaf)

  const nodes: Node<TabelNodeData>[] = tabellen.map((tabel) => {
    const { x, y } = graaf.node(tabel.table_name)
    const hoogte = hoogtePerTabel.get(tabel.table_name) ?? 100
    return {
      id: tabel.table_name,
      type: 'tabel',
      position: { x: x - NODE_BREEDTE / 2, y: y - hoogte / 2 },
      data: { tabel },
      draggable: true,
    }
  })

  return { nodes, edges }
}

interface Props {
  tabellen: TableMetadata[]
}

function DatamodelErd({ tabellen }: Props) {
  const graaf = useMemo(() => bouwGraaf(tabellen), [tabellen])
  const [nodes, setNodes, onNodesChange] = useNodesState(graaf.nodes)
  const [geselecteerd, setGeselecteerd] = useState<TableMetadata | null>(null)

  useEffect(() => {
    setNodes(graaf.nodes)
  }, [graaf.nodes, setNodes])

  const attributenRijen = geselecteerd
    ? geselecteerd.columns.map((kolom) => ({
        Kolom: kolom.column_name,
        Beschrijving: kolom.purpose ?? '',
        Relatie: kolom.relations ?? '',
      }))
    : []

  return (
    <div className="datamodel-erd-layout">
      <div className="datamodel-erd-canvas">
        <ReactFlow
          nodes={nodes}
          edges={graaf.edges}
          nodeTypes={nodeTypes}
          onNodesChange={onNodesChange}
          onNodeClick={(_, node) => setGeselecteerd((node.data as TabelNodeData).tabel)}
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
            <h3>{geselecteerd.table_name}</h3>
            <button
              type="button"
              className="datamodel-detail-sluit"
              onClick={() => setGeselecteerd(null)}
              aria-label="Sluit attributenoverzicht"
            >
              &times;
            </button>
          </div>
          {geselecteerd.purpose && <p className="datamodel-doel">{geselecteerd.purpose}</p>}
          <ResultaatTabel rijen={attributenRijen} />
        </div>
      ) : (
        <p className="datamodel-erd-hint">Klik op een tabel voor het volledige attributenoverzicht.</p>
      )}
    </div>
  )
}

export default DatamodelErd
