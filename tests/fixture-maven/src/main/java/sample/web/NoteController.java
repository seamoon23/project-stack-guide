package sample.web;

import java.util.List;

import org.apache.commons.lang3.StringUtils;
import org.springframework.stereotype.Controller;
import org.springframework.web.servlet.ModelAndView;

/**
 * 주석에 적힌 이름은 사용으로 세지 않는다: org.quartz.Scheduler
 */
@Controller
public class NoteController {
    // org.apache.commons.io.FileUtils 로 바꿀 예정
    public ModelAndView list(List<String> names) {
        ModelAndView mv = new ModelAndView("notes");
        mv.addObject("title", StringUtils.join(names, ","));
        return mv;
    }
}
