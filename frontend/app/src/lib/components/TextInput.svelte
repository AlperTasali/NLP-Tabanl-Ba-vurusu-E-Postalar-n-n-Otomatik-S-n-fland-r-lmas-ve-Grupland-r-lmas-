<script>
  let {
    label,
    value = $bindable(''),
    type = 'text',
    placeholder = '',
    error = '',
    autocomplete = 'off',
    rows = undefined,
    required = false,
    disabled = false,
  } = $props();

  const uid = Math.random().toString(36).slice(2, 9);
  const inputId = `field-${uid}`;
  let showPassword = $state(false);
  const effectiveType = $derived(
    type === 'password' && showPassword ? 'text' : type,
  );
</script>

<div class="field">
  {#if label}
    <label class="mono-label" for={inputId}>{label}</label>
  {/if}
  <div class="input-row" class:has-error={!!error}>
    {#if rows}
      <textarea
        id={inputId}
        bind:value
        {placeholder}
        {rows}
        {required}
        {disabled}
        autocomplete={autocomplete}
      ></textarea>
    {:else}
      <input
        id={inputId}
        bind:value
        type={effectiveType}
        {placeholder}
        {required}
        {disabled}
        autocomplete={autocomplete}
      />
    {/if}
    {#if type === 'password' && !disabled}
      <button
        type="button"
        class="toggle"
        onclick={() => (showPassword = !showPassword)}
        aria-label={showPassword ? 'Şifreyi gizle' : 'Şifreyi göster'}
      >
        {showPassword ? 'Gizle' : 'Göster'}
      </button>
    {/if}
  </div>
  {#if error}
    <p class="error-text" role="alert">{error}</p>
  {/if}
</div>

<style>
  .field {
    display: flex;
    flex-direction: column;
    gap: var(--space-1);
    margin-bottom: var(--space-4);
    min-width: 0;
  }

  .input-row {
    display: flex;
    align-items: stretch;
    background: var(--paper);
    border: var(--border);
    border-radius: 0;
  }

  .input-row:focus-within {
    outline: 2px solid var(--ink);
    outline-offset: 2px;
  }

  .input-row.has-error {
    border-color: var(--error-text);
  }

  input,
  textarea {
    flex: 1;
    min-width: 0;
    border: 0;
    background: transparent;
    color: var(--ink);
    font-size: 16px;
    padding: var(--space-3) var(--space-4);
    min-height: 48px;
  }

  input::placeholder,
  textarea::placeholder {
    color: var(--muted);
    opacity: 0.85;
  }

  input:disabled,
  textarea:disabled {
    color: var(--muted);
    cursor: not-allowed;
  }

  textarea {
    resize: vertical;
    line-height: 1.5;
  }

  input:focus,
  textarea:focus {
    outline: none;
  }

  .toggle {
    border: 0;
    border-left: 2px solid var(--ink);
    border-radius: 0;
    background: var(--card);
    color: var(--signal-text);
    font-family: var(--font-mono);
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    padding: 0 var(--space-3);
    min-height: 48px;
    min-width: 72px;
    transition: background 0.12s ease, color 0.12s ease;
  }

  .toggle:hover {
    background: var(--ink);
    color: var(--paper);
  }

  .error-text {
    margin: 0;
    color: var(--error-text);
    font-size: 13px;
    font-weight: 600;
  }
</style>
