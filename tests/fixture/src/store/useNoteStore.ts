import { create } from 'zustand';

type Note = { id: string; title: string; body: string };

type NoteState = {
  notes: Note[];
  setNotes: (notes: Note[]) => void;
};

export const useNoteStore = create<NoteState>((set) => ({
  notes: [],
  setNotes: (notes) => set({ notes }),
}));
