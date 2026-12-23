package sample;

import static org.junit.Assert.assertNotNull;

import org.junit.Test;

import sample.util.NoteExport;

public class NoteExportTest {
    @Test
    public void json() {
        assertNotNull(new NoteExport().toJson("a"));
    }
}
