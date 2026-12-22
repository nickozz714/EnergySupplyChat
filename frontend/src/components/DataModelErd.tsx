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
import ResultTable from './ResultTable'

const FK_PATTERN = /^FK -> (\w+)\.(\w+)$/

interface TableNodeData {
  table: TableMetadata
}

function TableNode({ data }: NodeProps<TableNodeData>) {
  const { table } = data
  return (
    <div className="tabel-node">
      <Handle type="target" position={Position.Top} />
      <div className="tabel-node-header">{table.table_name}</div>
      <ul className="tabel-node-kolommen">
        {table.columns.map((column) => (
          <li key={column.column_name} className="tabel-node-kolom" title={column.purpose ?? undefined}>
            <span className="tabel-node-kolomnaam">{column.column_name}</span>
            {column.relations === 'PK' && <span className="tabel-node-badge tabel-node-badge-pk">PK</span>}
            {column.relations?.startsWith('FK') && (
              <span className="tabel-node-badge tabel-node-badge-fk">FK</span>
            )}
          </li>
        ))}
      </ul>
      <Handle type="source" position={Position.Bottom} />
    </div>
  )
}

const nodeTypes = { table: TableNode }

const NODE_WIDTH = 220

function buildGraph(tables: TableMetadata[]): { nodes: Node<TableNodeData>[]; edges: Edge[] } {
  const edges: Edge[] = []
  for (const table of tables) {
    for (const column of table.columns) {
      const match = column.relations?.match(FK_PATTERN)
      if (match) {
        const [, targetTable] = match
        edges.push({
          id: `${table.table_name}.${column.column_name}->${targetTable}`,
          source: table.table_name,
          target: targetTable,
          label: column.column_name,
          type: 'smoothstep',
          labelStyle: { fontSize: 11, fill: '#8a8f9c' },
          style: { stroke: '#a6c5ea' },
        })
      }
    }
  }

  const graph = new dagre.graphlib.Graph()
  graph.setDefaultEdgeLabel(() => ({}))
  graph.setGraph({ rankdir: 'TB', nodesep: 50, ranksep: 80 })

  const heightPerTable = new Map<string, number>()
  for (const table of tables) {
    const height = 44 + table.columns.length * 22 + 12
    heightPerTable.set(table.table_name, height)
    graph.setNode(table.table_name, { width: NODE_WIDTH, height: height })
  }
  for (const edge of edges) {
    graph.setEdge(edge.source, edge.target)
  }
  dagre.layout(graph)

  const nodes: Node<TableNodeData>[] = tables.map((table) => {
    const { x, y } = graph.node(table.table_name)
    const height = heightPerTable.get(table.table_name) ?? 100
    return {
      id: table.table_name,
      type: 'table',
      position: { x: x - NODE_WIDTH / 2, y: y - height / 2 },
      data: { table },
      draggable: true,
    }
  })

  return { nodes, edges }
}

interface Props {
  tables: TableMetadata[]
}

function DataModelErd({ tables }: Props) {
  const graph = useMemo(() => buildGraph(tables), [tables])
  const [nodes, setNodes, onNodesChange] = useNodesState(graph.nodes)
  const [selected, setSelected] = useState<TableMetadata | null>(null)

  useEffect(() => {
    setNodes(graph.nodes)
  }, [graph.nodes, setNodes])

  const attributeRows = selected
    ? selected.columns.map((column) => ({
        Kolom: column.column_name,
        Beschrijving: column.purpose ?? '',
        Relatie: column.relations ?? '',
      }))
    : []

  return (
    <div className="datamodel-erd-layout">
      <div className="datamodel-erd-canvas">
        <ReactFlow
          nodes={nodes}
          edges={graph.edges}
          nodeTypes={nodeTypes}
          onNodesChange={onNodesChange}
          onNodeClick={(_, node) => setSelected((node.data as TableNodeData).table)}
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
            <h3>{selected.table_name}</h3>
            <button
              type="button"
              className="datamodel-detail-sluit"
              onClick={() => setSelected(null)}
              aria-label="Sluit attributenoverzicht"
            >
              &times;
            </button>
          </div>
          {selected.purpose && <p className="datamodel-doel">{selected.purpose}</p>}
          <ResultTable rows={attributeRows} />
        </div>
      ) : (
        <p className="datamodel-erd-hint">Klik op een tabel voor het volledige attributenoverzicht.</p>
      )}
    </div>
  )
}

export default DataModelErd
