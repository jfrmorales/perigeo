// Pregunta con «cancelar» enfocado, inmune a la pulsación que la abre y con plazo.

import { DialogButton, Focusable, ModalRoot, showModal } from "@decky/ui";
import { useEffect, useRef, useState } from "react";
import type { Answer } from "../lib/flow";
import { t } from "../lib/i18n";
import { armed, secondsLeft } from "../lib/gate";

export interface Option {
  answer: Exclude<Answer, "cancel">;
  label: string;
}

interface Props {
  title: string;
  lines: string[];
  cancelLabel: string;
  options: Option[];
  onAnswer(answer: Answer): void;
  closeModal?(): void;
}

function ConfirmDialog({ title, lines, cancelLabel, options, onAnswer, closeModal }: Props) {
  const openedAt = useRef(Date.now());
  const answered = useRef(false);
  const [left, setLeft] = useState(secondsLeft(openedAt.current, openedAt.current));

  const answer = (value: Answer) => {
    if (answered.current) return;
    // Cancelar se admite siempre; aceptar, solo pasado el margen inicial.
    if (value !== "cancel" && !armed(openedAt.current, Date.now())) return;
    answered.current = true;
    onAnswer(value);
    closeModal?.();
  };

  useEffect(() => {
    const timer = setInterval(() => {
      const seconds = secondsLeft(openedAt.current, Date.now());
      setLeft(seconds);
      if (seconds === 0) answer("cancel");
    }, 250);
    return () => {
      clearInterval(timer);
      // Cerrada por otra vía: como si se cancelara.
      if (!answered.current) {
        answered.current = true;
        onAnswer("cancel");
      }
    };
    // Las props no cambian mientras la ventana está abierta.
  }, []);

  return (
    <ModalRoot onCancel={() => answer("cancel")} bHideCloseIcon bDisableBackgroundDismiss>
      <h2 style={{ marginTop: 0 }}>{title}</h2>
      {lines.map((line) => (
        <p key={line}>{line}</p>
      ))}
      <p style={{ opacity: 0.6 }}>{t("countdown", { seconds: left })}</p>
      <Focusable style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
        <DialogButton preferredFocus onClick={() => answer("cancel")}>
          {cancelLabel}
        </DialogButton>
        {options.map((option) => (
          <DialogButton key={option.answer} onClick={() => answer(option.answer)}>
            {option.label}
          </DialogButton>
        ))}
      </Focusable>
    </ModalRoot>
  );
}

export function confirm(props: Omit<Props, "onAnswer" | "closeModal">): Promise<Answer> {
  return new Promise((resolve) => {
    showModal(<ConfirmDialog {...props} onAnswer={resolve} />);
  });
}
