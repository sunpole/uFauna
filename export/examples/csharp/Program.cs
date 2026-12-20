// Пример интеграции uFauna (animal-cards) на C# / .NET 8+ через System.Text.Json.
// Запуск: dotnet run --project AnimalCards.csproj -- <папка_с_animals.json_и_questions.json>
using System.Text.Json;

string baseDir = args.Length > 0 ? args[0] : Directory.GetCurrentDirectory();
string cardsPath = Path.Combine(baseDir, "animals.json");
string quizPath = Path.Combine(baseDir, "questions.json");
using var cardsDoc = JsonDocument.Parse(File.ReadAllText(cardsPath));
using var quizDoc = JsonDocument.Parse(File.ReadAllText(quizPath));

JsonElement cards = cardsDoc.RootElement.GetProperty("cards");
JsonElement questions = quizDoc.RootElement.GetProperty("questions");
JsonElement types = quizDoc.RootElement.GetProperty("meta").GetProperty("types");

if (cards.GetArrayLength() != 136) throw new Exception($"Ожидалось 136 карточек, получено {cards.GetArrayLength()}");
if (questions.GetArrayLength() != 816) throw new Exception($"Ожидалось 816 вопросов, получено {questions.GetArrayLength()}");
if (types.GetArrayLength() != 6) throw new Exception("Ожидалось 6 групп вопросов");

int checkedQuestions = 0;
foreach (JsonElement q in questions.EnumerateArray())
{
    JsonElement opts = q.GetProperty("options");
    if (opts.GetArrayLength() != 4) throw new Exception($"options != 4 у {q.GetProperty("id").GetString()}");
    int correct = 0, answerIndex = q.GetProperty("answerIndex").GetInt32();
    string answerWord = q.GetProperty("answer").GetProperty("word").GetString()!;
    int i = 0;
    foreach (JsonElement o in opts.EnumerateArray())
    {
        bool isCorrect = o.GetProperty("correct").GetBoolean();
        if (isCorrect) correct++;
        if (i == answerIndex && (o.GetProperty("word").GetString() != answerWord || !isCorrect))
            throw new Exception($"answerIndex не совпал у {q.GetProperty("id").GetString()}");
        i++;
    }
    if (correct != 1) throw new Exception($"correct != 1 у {q.GetProperty("id").GetString()}");
    checkedQuestions++;
}

Console.WriteLine($"OK: {cards.GetArrayLength()} карточек, {questions.GetArrayLength()} вопросов, {types.GetArrayLength()} групп, проверено {checkedQuestions} (C#)");

foreach (JsonElement c in cards.EnumerateArray())
{
    if (c.GetProperty("id").GetString() == "lev")
    {
        JsonElement r = c.GetProperty("roles");
        Console.WriteLine($"Карточка: {c.GetProperty("title").GetString()} — самец: {r.GetProperty("male").GetProperty("word").GetString()}, самка: {r.GetProperty("female").GetProperty("word").GetString()}, детёныш: {r.GetProperty("young").GetProperty("word").GetString()}");
        Console.WriteLine($"Аудио: {r.GetProperty("male").GetProperty("audio").GetString()}");
        break;
    }
}
foreach (JsonElement q in questions.EnumerateArray())
{
    if (q.GetProperty("id").GetString() == "mom_of_young--korova")
    {
        var opts = new List<string>();
        foreach (JsonElement o in q.GetProperty("options").EnumerateArray()) opts.Add(o.GetProperty("word").GetString()!);
        Console.WriteLine($"Вопрос: {q.GetProperty("prompt").GetString()} | варианты: {string.Join(", ", opts)} | ответ: {q.GetProperty("answer").GetProperty("word").GetString()}");
        break;
    }
}
