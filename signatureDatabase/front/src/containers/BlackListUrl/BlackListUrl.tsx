import InputElement from "../../components/UI/InputElement/InputElement";
import PaginationCustom from "../../components/UI/Pagination/PaginationCustom";
import TableGeneral from "../../components/TableGeneral/TableGeneral";
import UrlIcon from "../../components/UI/Icons/UrlIcon";
import UrlLiteIcon from "../../components/UI/Icons/UrlLiteIcon";
import ArrowIcon from "../../components/UI/Icons/ArrowIcon";
import CalendarIcon from "../../components/UI/Icons/CalendarIcon";
import { getUrlList } from "./store/urlThunks";
import { useAppDispatch, useAppSelector } from "../../app/hooks";
import { selectUser } from "../../components/user/store/userSelectors";
import { selectUrlList, selectUrlLimit, selectUrlListTotal } from "./store/urlSelectors";
import { useEffect } from "react";
import type { SearchQueryParamsItems } from "../../types";
import GeneralPageLayot from "../../components/GeneralPage/GeneralPage";
import InfoCardsLinks from "../../components/UI/InfoCards/InfoCardsLinks/InfoCardsLinks";
import { Box } from "@mui/material";
import SearchInput from "../../components/SearchInput/SearchInput";
import { useSearchParams } from "react-router";
import { PAGE_LIMIT } from "../../constants";
import { formatDateTime } from "../../utils/formatDateTime";
import AccessTimeIcon from "@mui/icons-material/AccessTime";
import UpdateIcon from "@mui/icons-material/Update";


const iconsStyle = {
  width: { xs: "16px", sm: "24px" },
  marginRight: { xs: "3px", sm: "10px" },
};

const arrowIconStyle = {
  opacity: 0,
  width: "18px",
  height: "22px",
};

const BlackListUrl = () => {
  const dispatch = useAppDispatch();

  const rows = useAppSelector(selectUrlList);
  const total = useAppSelector(selectUrlListTotal);
  const limit = useAppSelector(selectUrlLimit);
  // Время создания/обновления показываем только авторизованным
  const isAuth = Boolean(useAppSelector(selectUser));

  const [searchParamsRouter, setSearchParamsRouter] = useSearchParams();
  // Номер страницы — из URL (?page=N), по умолчанию 1
  const page = Math.max(1, Number(searchParamsRouter.get("page")) || 1);

  const setSearch = (item: SearchQueryParamsItems) => {
    const params = new URLSearchParams(searchParamsRouter);
    params.set("search", item.value);
    params.set("page", "1");
    setSearchParamsRouter(params);
  };

  // isAuth в зависимостях: после входа/выхода перезапрашиваем — бэкенд отдаёт
  // даты создания/обновления только авторизованным
  useEffect(() => {
    dispatch(
      getUrlList({
        search: searchParamsRouter.get("search") ?? undefined,
        limit: PAGE_LIMIT,
        offset: (page - 1) * PAGE_LIMIT,
      }),
    );
  }, [dispatch, isAuth, searchParamsRouter, page]);

  // Порядок ключей задаёт порядок колонок (см. TableItem)
  const mappedRows = rows.map((row) => ({
    id: row.id,
    url_source: row.url_source,
    attack_date: formatDateTime(row.attack_date),
    ...(isAuth && {
      created_date: formatDateTime(row.created_date),
      updated_date: formatDateTime(row.updated_date),
    }),
  }));

  const titles = [
    <>
      <UrlIcon
        sx={{
          ...iconsStyle,
          display: { xs: "none", sm: "inline-block" },
        }}
      />
      <UrlLiteIcon
        sx={{
          ...iconsStyle,
          display: { xs: "inline-block", sm: "none" },
        }}
      />
      URL
      <ArrowIcon className="arrowIcon" sx={arrowIconStyle} />
    </>,

    <>
      <CalendarIcon sx={iconsStyle} />
      Дата обнаружения
      <ArrowIcon className="arrowIcon" sx={arrowIconStyle} />
    </>,
  ];

  if (isAuth) {
    titles.push(
      <>
        <AccessTimeIcon sx={iconsStyle} />
        Создано
        <ArrowIcon className="arrowIcon" sx={arrowIconStyle} />
      </>,
      <>
        <UpdateIcon sx={iconsStyle} />
        Обновлено
        <ArrowIcon className="arrowIcon" sx={arrowIconStyle} />
      </>,
    );
  }

  return (
    <GeneralPageLayot
      title="Black list URL"
      subtitle="Список URL, признанных вредоносными"
      topActions={
        <>
          <Box marginBottom={"20px"} display={{ xs: "block", sm: "none" }}>
            <InfoCardsLinks />
          </Box>

          <Box display={{ xs: "block", sm: "none" }}>
            <SearchInput searchFunc={setSearch} />
          </Box>
        </>
      }
      pagination={
        <PaginationCustom
          total={total}
          limit={limit}
          page={page}
        />
      }
    >
      <InputElement />
      <TableGeneral titles={titles} rows={mappedRows} />
    </GeneralPageLayot>
  );
};

export default BlackListUrl;
