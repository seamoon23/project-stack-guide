package sample.util;

import com.google.gson.*;
import org.apache.poi.xssf.usermodel.XSSFWorkbook;
import static org.apache.commons.lang3.StringUtils.isBlank;

public class NoteExport {
    /* import 없이 전체 이름으로 쓰는 경우 */
    private final org.json.simple.JSONObject meta = new org.json.simple.JSONObject();

    public String toJson(Object note) {
        return new Gson().toJson(note);
    }

    public XSSFWorkbook toExcel(String name) {
        return isBlank(name) ? null : new XSSFWorkbook();
    }
}
