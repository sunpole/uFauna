// Пример интеграции uFauna (animal-cards) на C++17 без внешних библиотек.
// Читает animals.csv и questions.csv (UTF-8, разделитель «;»).
// Сборка: g++ -std=c++17 -O2 -o animal_cards animal_cards.cpp
// Запуск:  ./animal_cards <папка_с_csv>   (по умолчанию текущая папка)
#include <algorithm>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#endif

static std::vector<std::string> splitSemicolon(const std::string& line) {
    std::vector<std::string> out;
    std::string cur;
    for (char ch : line) {
        if (ch == ';') { out.push_back(cur); cur.clear(); }
        else if (ch != '\r') { cur.push_back(ch); }
    }
    out.push_back(cur);
    return out;
}

static std::vector<std::vector<std::string>> readCsv(const std::string& path) {
    std::ifstream in(path, std::ios::binary);
    if (!in) throw std::runtime_error("Не открывается файл: " + path);
    std::vector<std::vector<std::string>> rows;
    std::string line;
    bool first = true;
    while (std::getline(in, line)) {
        if (first && line.size() >= 3 &&
            static_cast<unsigned char>(line[0]) == 0xEF &&
            static_cast<unsigned char>(line[1]) == 0xBB &&
            static_cast<unsigned char>(line[2]) == 0xBF) {
            line.erase(0, 3);
        }
        first = false;
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (line.empty()) continue;
        rows.push_back(splitSemicolon(line));
    }
    return rows;
}

static size_t columnIndex(const std::vector<std::string>& header, const std::string& name) {
    for (size_t i = 0; i < header.size(); ++i) if (header[i] == name) return i;
    throw std::runtime_error("Нет колонки: " + name);
}

int main(int argc, char** argv) {
#ifdef _WIN32
    SetConsoleOutputCP(CP_UTF8);
#endif
    std::string base = (argc > 1) ? argv[1] : ".";
    try {
        auto cards = readCsv(base + "/animals.csv");
        auto questions = readCsv(base + "/questions.csv");
        if (cards.size() < 2 || questions.size() < 2) throw std::runtime_error("Пустые CSV");

        const auto& ch = cards[0];
        const auto& qh = questions[0];
        size_t cId = columnIndex(ch, "id"), cTitle = columnIndex(ch, "title");
        size_t cMale = columnIndex(ch, "male"), cFemale = columnIndex(ch, "female"), cYoung = columnIndex(ch, "young");
        size_t cMaleAudio = columnIndex(ch, "male_audio"), cFemaleAudio = columnIndex(ch, "female_audio"), cYoungAudio = columnIndex(ch, "young_audio");
        size_t qId = columnIndex(qh, "id"), qPrompt = columnIndex(qh, "prompt"), qAns = columnIndex(qh, "answer_word");
        size_t qIdx = columnIndex(qh, "answer_index"), qOpt1 = columnIndex(qh, "option1"), qAudio = columnIndex(qh, "prompt_audio");

        size_t cardCount = cards.size() - 1;
        size_t questionCount = questions.size() - 1;
        if (cardCount != 136) throw std::runtime_error("Ожидалось 136 карточек, получено " + std::to_string(cardCount));
        if (questionCount != 816) throw std::runtime_error("Ожидалось 816 вопросов, получено " + std::to_string(questionCount));

        for (size_t i = 1; i < cards.size(); ++i) {
            if (cards[i].size() != ch.size()) throw std::runtime_error("Битая строка animals.csv: " + cards[i][0]);
        }
        for (size_t i = 1; i < questions.size(); ++i) {
            const auto& q = questions[i];
            if (q.size() != qh.size()) throw std::runtime_error("Битая строка questions.csv: " + q[0]);
            int idx = std::stoi(q[qIdx]);
            if (idx < 0 || idx > 3) throw std::runtime_error("answer_index вне 0..3: " + q[qId]);
            if (q[qOpt1 + static_cast<size_t>(idx)] != q[qAns]) throw std::runtime_error("answer_index не совпал с answer_word: " + q[qId]);
        }

        std::cout << "OK: " << cardCount << " карточек, " << questionCount << " вопросов, 6 групп (C++)\n";
        for (size_t i = 1; i < cards.size(); ++i) {
            const auto& c = cards[i];
            if (c[cId] == "lev") {
                std::cout << "Карточка: " << c[cTitle] << " — самец: " << c[cMale] << ", самка: " << c[cFemale]
                          << ", детёныш: " << c[cYoung] << "\n";
                std::cout << "Аудио: " << c[cMaleAudio] << ", " << c[cFemaleAudio] << ", " << c[cYoungAudio] << "\n";
                break;
            }
        }
        for (size_t i = 1; i < questions.size(); ++i) {
            const auto& q = questions[i];
            if (q[qId] == "mom_of_young--korova") {
                std::cout << "Вопрос: " << q[qPrompt] << " | варианты: " << q[qOpt1] << ", " << q[qOpt1 + 1] << ", "
                          << q[qOpt1 + 2] << ", " << q[qOpt1 + 3] << " | ответ: " << q[qAns] << "\n";
                std::cout << "Аудио вопроса: " << q[qAudio] << "\n";
                break;
            }
        }
    } catch (const std::exception& e) {
        std::cerr << "Ошибка: " << e.what() << "\n";
        return 1;
    }
    return 0;
}
