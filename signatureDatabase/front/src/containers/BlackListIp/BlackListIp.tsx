import PaginationCustom from "../../components/UI/Pagination/PaginationCustom";
import InputElement from "../../components/UI/InputElement/InputElement";
import TableGeneral from "../../components/TableGeneral/TableGeneral";
import IpIcon from "../../components/UI/Icons/IpIcon";
import ArrowIcon from "../../components/UI/Icons/ArrowIcon";
import GeolocationIcon from "../../components/UI/Icons/GeolocationIcon";
import CalendarIcon from "../../components/UI/Icons/CalendarIcon";
import { useAppDispatch, useAppSelector } from "../../app/hooks";
import { selectUser } from "../../components/user/store/userSelectors";
import { selectIpList, selectIpTotal, selectIpLimit } from "./store/ipSelectors";
import { useEffect } from "react";
import { getIpList } from "./store/ipThunks";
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


const BlackListIp = () => {
  const dispatch = useAppDispatch();
  const rows = useAppSelector(selectIpList);
  const total = useAppSelector(selectIpTotal);
  const limit = useAppSelector(selectIpLimit);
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
      getIpList({
        search: searchParamsRouter.get("search") ?? undefined,
        limit: PAGE_LIMIT,
        offset: (page - 1) * PAGE_LIMIT,
      }),
    );
  }, [dispatch, isAuth, searchParamsRouter, page]);

  // Порядок ключей задаёт порядок колонок (см. TableItem)
  const mappedRows = rows.map((row) => ({
    id: row.id,
    ip_source: row.ip_source,
    country_source: row.country_source,
    attack_date: formatDateTime(row.attack_date),
    ...(isAuth && {
      created_date: formatDateTime(row.created_date),
      updated_date: formatDateTime(row.updated_date),
    }),
  }));

  const titles = [
    <>
      <IpIcon sx={iconsStyle} />
      Ip-адресс
      <ArrowIcon className="arrowIcon" sx={arrowIconStyle} />
    </>,
    <>
      <GeolocationIcon sx={iconsStyle} />
      Страна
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
      title="Black list IP"
      subtitle="Список IP-адрессов, признанных вредоносными"
      topActions={
        <>
          <Box marginBottom={"20px"} display={{ xs: "block", sm: "none" }}>
            <InfoCardsLinks />
          </Box>

          <Box display={{ xs: "block", sm: "none" }}>
            <SearchInput searchFunc={setSearch}/>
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

export default BlackListIp;
