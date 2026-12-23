import { Plus, Trash2 } from 'lucide-react';
import AutoTextarea from './AutoTextarea';

export default function EditableTextList({
  items,
  onChange,
  placeholder = 'Add details…',
  addLabel = 'Add item',
  emptyText = 'No items yet.',
  itemLabel = 'Item',
}) {
  const list = Array.isArray(items) ? items : [];

  const updateItem = (index, value) => {
    const next = list.slice();
    next[index] = value;
    onChange(next);
  };

  const removeItem = (index) => {
    onChange(list.filter((_, itemIndex) => itemIndex !== index));
  };

  const addItem = () => {
    onChange([...list, '']);
  };

  return (
    <div className="editable-list">
      {list.length === 0 ? <p className="list-empty">{emptyText}</p> : null}
      {list.map((item, index) => (
        <div className="editable-row" key={`item-${index}`}>
          <AutoTextarea
            value={typeof item === 'string' ? item : ''}
            onChange={(event) => updateItem(index, event.target.value)}
            placeholder={placeholder}
            aria-label={`${itemLabel} ${index + 1}`}
          />
          <button
            type="button"
            className="icon-btn icon-btn-danger"
            onClick={() => removeItem(index)}
            aria-label={`Delete ${itemLabel.toLowerCase()} ${index + 1}`}
            title="Delete item"
          >
            <Trash2 size={16} aria-hidden="true" />
          </button>
        </div>
      ))}
      <button type="button" className="btn btn-ghost btn-sm add-item-btn" onClick={addItem}>
        <Plus size={15} aria-hidden="true" />
        {addLabel}
      </button>
    </div>
  );
}
