import { TextField, InputAdornment, Box } from "@mui/material";
import SearchIcon from "@mui/icons-material/Search";
import { useState } from "react";
import { useSearchParams } from "react-router";

// Компактный поиск над таблицей (десктоп). Пишет значение в query-параметр `search`;
// бэкенд сам определяет, по какому полю искать (IP/год/страна, URL, CVE/сигнатура).
const InputElement = () => {
  const [searchParamsRouter, setSearchParamsRouter] = useSearchParams();
  const [searchItem, setSearchItem] = useState(
    searchParamsRouter.get("search") ?? "",
  );

  const search = () => {
    const value = searchItem.trim();
    const params = new URLSearchParams(searchParamsRouter);

    // Пустая строка сбрасывает фильтр
    if (value === "") {
      if (!params.has("search")) return;
      params.delete("search");
    } else {
      params.set("search", value);
    }
    params.set("page", "1");
    setSearchParamsRouter(params);
  };

  return (
    <Box
      marginLeft={"auto"}
      display={{ xs: "none", sm: "flex" }}
      alignItems={"center"}
      maxWidth={"482px"}
      marginRight={"19px"}
      marginBottom={"23px"}
    >
      <TextField
        onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
          setSearchItem(e.target.value)
        }
        value={searchItem}
        onKeyDown={(e) => {
          if (e.key === "Enter") {
            search();
          }
        }}
        placeholder="Поиск..."
        variant="outlined"
        fullWidth
        sx={{
          "& .MuiOutlinedInput-root": {
            height: "32px",
            backgroundColor: "#FBFBFB",
            borderRadius: "30px",
            paddingRight: "10px",
            fontSize: "14px",
            // Убираем рамку в обычном состоянии
            "& fieldset": {
              border: "none",
            },
            // Убираем рамку при наведении
            "&:hover fieldset": {
              border: "none",
            },
            // Убираем рамку при фокусе
            "&.Mui-focused fieldset": {
              border: "none",
            },
          },
          // Настройка самого поля ввода (отступы текста)
          "& .MuiInputBase-input": {
            padding: "0 16px",
            height: "100%",
          },
        }}
        InputProps={{
          // Иконка лупы в конце поля
          endAdornment: (
            <InputAdornment position="end">
              <SearchIcon
                onClick={search}
                sx={{
                  color: "#000000",
                  fontSize: "20px",
                  cursor: "pointer",
                }}
              />
            </InputAdornment>
          ),
        }}
      />
    </Box>
  );
};

export default InputElement;
