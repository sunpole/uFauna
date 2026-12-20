import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

/**
 * Пример интеграции uFauna (animal-cards) на Java 17+ без внешних библиотек.
 * Читает animals.csv и questions.csv (разделитель «;», UTF-8 с BOM).
 * Запуск: java AnimalCards <папка_с_csv>   (по умолчанию текущая папка)
 */
public class AnimalCards {
    static List<String[]> readCsv(Path file) throws IOException {
        List<String> lines = Files.readAllLines(file, StandardCharsets.UTF_8);
        List<String[]> rows = new ArrayList<>();
        for (int i = 0; i < lines.size(); i++) {
            String line = lines.get(i);
            if (i == 0 && !line.isEmpty() && line.charAt(0) == '\uFEFF') line = line.substring(1);
            if (line.isEmpty()) continue;
            rows.add(line.split(";", -1));
        }
        return rows;
    }

    static int col(String[] header, String name) {
        for (int i = 0; i < header.length; i++) if (header[i].equals(name)) return i;
        throw new IllegalArgumentException("Нет колонки " + name);
    }

    public static void main(String[] args) throws Exception {
        Path base = Path.of(args.length > 0 ? args[0] : ".");
        List<String[]> cards = readCsv(base.resolve("animals.csv"));
        List<String[]> questions = readCsv(base.resolve("questions.csv"));
        String[] ch = cards.get(0), qh = questions.get(0);
        int cTitle = col(ch, "title"), cMale = col(ch, "male"), cFemale = col(ch, "female"), cYoung = col(ch, "young");
        int qId = col(qh, "id"), qPrompt = col(qh, "prompt"), qAns = col(qh, "answer_word"), qIdx = col(qh, "answer_index");
        int qOpt1 = col(qh, "option1"), qAudio = col(qh, "prompt_audio");

        List<String[]> cardRows = cards.subList(1, cards.size());
        List<String[]> qRows = questions.subList(1, questions.size());
        if (cardRows.size() != 136) throw new IllegalStateException("Ожидалось 136 карточек, получено " + cardRows.size());
        if (qRows.size() != 816) throw new IllegalStateException("Ожидалось 816 вопросов, получено " + qRows.size());
        for (String[] c : cardRows) if (c.length != ch.length) throw new IllegalStateException("Битая строка animals.csv: " + c[0]);
        for (String[] q : qRows) {
            if (q.length != qh.length) throw new IllegalStateException("Битая строка questions.csv: " + q[0]);
            int idx = Integer.parseInt(q[qIdx]);
            if (idx < 0 || idx > 3) throw new IllegalStateException("answer_index вне 0..3: " + q[qId]);
            if (!q[qOpt1 + idx].equals(q[qAns])) throw new IllegalStateException("answer_index не совпал с answer_word: " + q[qId]);
        }

        System.out.println("OK: " + cardRows.size() + " карточек, " + qRows.size() + " вопросов, 6 групп (Java)");
        for (String[] c : cardRows) {
            if (c[0].equals("lev")) {
                System.out.println("Карточка: " + c[cTitle] + " — самец: " + c[cMale] + ", самка: " + c[cFemale] + ", детёныш: " + c[cYoung]);
                break;
            }
        }
        for (String[] q : qRows) {
            if (q[qId].equals("mom_of_young--korova")) {
                System.out.println("Вопрос: " + q[qPrompt] + " | ответ: " + q[qAns] + " | аудио вопроса: " + q[qAudio]);
                break;
            }
        }
    }
}
