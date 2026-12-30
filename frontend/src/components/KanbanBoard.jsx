import {
  DndContext,
  PointerSensor,
  KeyboardSensor,
  useSensor,
  useSensors,
  useDraggable,
  useDroppable,
  closestCenter,
} from "@dnd-kit/core";

import { CSS } from "@dnd-kit/utilities";

import {
  GripVertical,
  Pencil,
  Trash2,
  MapPin,
  CalendarDays,
  BriefcaseBusiness,
  ExternalLink,
} from "lucide-react";

const STATUSES = [
  "Applied",
  "Shortlisted",
  "Interview",
  "Offer",
  "Rejected",
  "Withdrawn",
];

const COLORS = {
  Applied: "#818cf8",
  Shortlisted: "#38bdf8",
  Interview: "#fbbf24",
  Offer: "#34d399",
  Rejected: "#f87171",
  Withdrawn: "#94a3b8",
};

// ==========================================
// DRAGGABLE APPLICATION CARD
// ==========================================

function ApplicationCard({
  application,
  onEdit,
  onDelete,
  onStatusChange,
  disabled,
}) {
  const {
    attributes,
    listeners,
    setNodeRef,
    setActivatorNodeRef,
    transform,
    isDragging,
  } = useDraggable({
    id: application.id,
    disabled,
  });

  const style = {
    transform: CSS.Translate.toString(transform),
    opacity: isDragging ? 0.85 : 1,
    zIndex: isDragging ? 100 : 1,
    position: "relative",
  };

  return (
    <article
      ref={setNodeRef}
      style={style}
      className={`kanban-card ${isDragging ? "kanban-dragging" : ""}`}
    >
      <div className="kanban-card-header">
        <div className="company-avatar">
          {application.company_name.charAt(0).toUpperCase()}
        </div>

        <button
          type="button"
          ref={setActivatorNodeRef}
          {...listeners}
          {...attributes}
          className="kanban-drag-handle"
          disabled={disabled}
          title="Drag to change status"
          aria-label={`Move ${application.company_name} application`}
        >
          <GripVertical size={20} />
        </button>
      </div>

      <h3>{application.company_name}</h3>

      <p className="kanban-job-title">{application.job_title}</p>

      <div className="kanban-card-details">
        {application.location && (
          <span>
            <MapPin size={14} />
            {application.location}
          </span>
        )}

        {application.salary && (
          <span>
            <BriefcaseBusiness size={14} />
            {application.salary}
          </span>
        )}

        <span>
          <CalendarDays size={14} />
          {application.applied_date}
        </span>
      </div>

      {application.interview_date && (
        <div className="kanban-interview-date">
          <CalendarDays size={14} />

          <span>
            Interview:{" "}
            {new Date(application.interview_date).toLocaleString("en-IN", {
              day: "numeric",
              month: "short",
              hour: "numeric",
              minute: "2-digit",
            })}
          </span>
        </div>
      )}

      <select
        className="kanban-status-select"
        value={application.status}
        disabled={disabled}
        aria-label={`Change status for ${application.company_name}`}
        onChange={(event) => onStatusChange(application.id, event.target.value)}
      >
        {STATUSES.map((status) => (
          <option key={status} value={status}>
            {status}
          </option>
        ))}
      </select>

      <div className="kanban-card-footer">
        <div
          className="kanban-card-status"
          style={{
            color: COLORS[application.status],
          }}
        >
          <span
            style={{
              background: COLORS[application.status],
            }}
          />

          {application.status}
        </div>

        <div className="table-actions">
          {application.job_url && /^https?:\/\//i.test(application.job_url) && (
            <a
              className="table-action"
              href={application.job_url}
              target="_blank"
              rel="noopener noreferrer"
              title="Open job listing"
            >
              <ExternalLink size={15} />
            </a>
          )}

          <button
            type="button"
            className="table-action"
            title="Edit application"
            aria-label="Edit application"
            disabled={disabled}
            onClick={() => onEdit(application)}
          >
            <Pencil size={15} />
          </button>

          <button
            type="button"
            className="table-action delete-action"
            title="Delete application"
            aria-label="Delete application"
            disabled={disabled}
            onClick={() => onDelete(application)}
          >
            <Trash2 size={15} />
          </button>
        </div>
      </div>
    </article>
  );
}

// ==========================================
// DROPPABLE STATUS COLUMN
// ==========================================

function KanbanColumn({
  status,
  applications,
  onEdit,
  onDelete,
  onStatusChange,
  disabled,
}) {
  const { setNodeRef, isOver } = useDroppable({
    id: status,
    disabled,
  });

  const color = COLORS[status];

  return (
    <section
      ref={setNodeRef}
      className={`kanban-column ${isOver ? "kanban-column-over" : ""}`}
      style={{
        borderTopColor: color,
      }}
    >
      <div className="kanban-column-header">
        <div className="kanban-column-title">
          <span className="kanban-column-dot" style={{ background: color }} />

          <h3>{status}</h3>
        </div>

        <span
          className="kanban-column-count"
          style={{
            color,
            background: `${color}18`,
          }}
        >
          {applications.length}
        </span>
      </div>

      <div className="kanban-column-content">
        {applications.map((application) => (
          <ApplicationCard
            key={application.id}
            application={application}
            onEdit={onEdit}
            onDelete={onDelete}
            onStatusChange={onStatusChange}
            disabled={disabled}
          />
        ))}

        {applications.length === 0 && (
          <div className="kanban-empty-column">
            <BriefcaseBusiness size={24} />

            <p>No applications</p>

            <span>Drop an application here</span>
          </div>
        )}
      </div>
    </section>
  );
}

// ==========================================
// MAIN KANBAN BOARD
// ==========================================

export default function KanbanBoard({
  applications,
  onStatusChange,
  onEdit,
  onDelete,
  disabled = false,
}) {
  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: {
        distance: 8,
      },
    }),

    useSensor(KeyboardSensor),
  );

  function handleDragEnd(event) {
    const { active, over } = event;

    if (!over || disabled) return;

    const application = applications.find((item) => item.id === active.id);

    if (!application) return;

    const newStatus = String(over.id);

    if (!STATUSES.includes(newStatus)) return;

    if (application.status === newStatus) return;

    onStatusChange(application.id, newStatus);
  }

  return (
    <div className="kanban-wrapper">
      <div className="kanban-instructions">
        <GripVertical size={17} />

        <span>
          Drag applications between columns or use the status dropdown to update
          their progress.
        </span>
      </div>

      <DndContext
        sensors={sensors}
        collisionDetection={closestCenter}
        onDragEnd={handleDragEnd}
      >
        <div className="kanban-board">
          {STATUSES.map((status) => (
            <KanbanColumn
              key={status}
              status={status}
              applications={applications.filter(
                (application) => application.status === status,
              )}
              onEdit={onEdit}
              onDelete={onDelete}
              onStatusChange={onStatusChange}
              disabled={disabled}
            />
          ))}
        </div>
      </DndContext>
    </div>
  );
}
