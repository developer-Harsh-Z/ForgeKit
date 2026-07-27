'use client';

import { useCallback, useMemo } from 'react';
import CodeMirror from '@uiw/react-codemirror';
import { oneDark } from '@codemirror/theme-one-dark';
import { javascript } from '@codemirror/lang-javascript';
import { python } from '@codemirror/lang-python';
import { html } from '@codemirror/lang-html';
import { css } from '@codemirror/lang-css';
import { json } from '@codemirror/lang-json';
import { yaml } from '@codemirror/lang-yaml';
import { markdown } from '@codemirror/lang-markdown';

const languageMap: Record<string, () => ReturnType<typeof javascript>> = {
  js: () => javascript({ jsx: true }),
  jsx: () => javascript({ jsx: true }),
  ts: () => javascript({ typescript: true }),
  tsx: () => javascript({ typescript: true, jsx: true }),
  py: () => python(),
  html: () => html(),
  css: () => css(),
  json: () => json(),
  yaml: () => yaml(),
  yml: () => yaml(),
  md: () => markdown(),
};

function getLanguageExtension(filename: string) {
  const ext = filename.split('.').pop()?.toLowerCase() ?? '';
  return (languageMap[ext] ?? (() => javascript()))();
}

interface CodeEditorProps {
  filename: string;
  value: string;
  onChange?: (value: string) => void;
}

export default function CodeEditor({
  filename,
  value,
  onChange,
}: CodeEditorProps) {
  const handleChange = useCallback(
    (val: string) => {
      onChange?.(val);
    },
    [onChange],
  );

  const extensions = useMemo(
    () => [getLanguageExtension(filename)],
    [filename],
  );

  return (
    <div className="h-full overflow-hidden">
      <CodeMirror
        value={value}
        height="100%"
        theme={oneDark}
        extensions={extensions}
        onChange={handleChange}
        basicSetup={{
          lineNumbers: true,
          highlightActiveLineGutter: true,
          foldGutter: true,
          autocompletion: true,
          bracketMatching: true,
          closeBrackets: true,
          indentOnInput: true,
          highlightActiveLine: true,
          tabSize: 2,
        }}
        style={{ height: '100%' }}
      />
    </div>
  );
}
