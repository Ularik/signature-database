import InputElement from "../../components/UI/InputElement/InputElement";
import GppMaybeOutlinedIcon from "@mui/icons-material/GppMaybeOutlined";
import PaginationCustom from "../../components/UI/Pagination/PaginationCustom";
import NotAuthTable from "../../components/UI/NotAuthTable/NotAuthTable";
import { useEffect, useState } from "react";
import type { BlackListCompromiseItem, SearchQueryParamsItems, User } from "../../types";
import DocIcon from "../../components/UI/Icons/DocIcon";
import CreateOutlinedIcon from "@mui/icons-material/CreateOutlined";
import TableGeneral from "../../components/TableGeneral/TableGeneral";
import ModalDescription from "../../components/UI/ModalDescription/ModalDescription";
import ArrowIcon from "../../components/UI/Icons/ArrowIcon";
import { useAppDispatch, useAppSelector } from "../../app/hooks";
import { getCompromises } from "./store/compromiseThunks";
import { selectCompromises, selectCompromisesTotal, selectCompromisesLimit } from "./store/compromiseSelectors";
import GeneralPageLayot from "../../components/GeneralPage/GeneralPage";
import InfoCardsLinks from "../../components/UI/InfoCards/InfoCardsLinks/InfoCardsLinks";
import { Box } from "@mui/material";
import SearchInput from "../../components/SearchInput/SearchInput";
import { useSearchParams } from "react-router";
import { PAGE_LIMIT } from "../../constants";
import { formatDateTime } from "../../utils/formatDateTime";
import AccessTimeIcon from "@mui/icons-material/AccessTime";
import UpdateIcon from "@mui/icons-material/Update";


const arrowIconStyle = {
  opacity: 0,
  width: "18px",
  height: "22px",
};

const iconsStyle = {
  width: { xs: "16px", sm: "24px" },
  marginRight: { xs: "3px", sm: "10px" },
};

interface Props {
  user: User | null;
}

const CompromiseIdentity: React.FC<Props> = ({ user }) => {
  const [signature, setSignature] = useState<BlackListCompromiseItem | null>(
    null,
  );
  const [isOpen, setIsOpen] = useState<boolean>(false);

  const openModal = (id: string | number) => {
    const signatureData = rows.find((row) => row.id === id);
    if (signatureData) {
      setSignature(signatureData);
      setIsOpen(true);
    }
  };

  const dispatch = useAppDispatch();
  const total = useAppSelector(selectCompromisesTotal);
  const limit = useAppSelector(selectCompromisesLimit);
  const rows = useAppSelector(selectCompromises);

  const mappedRows = rows.map((row) => ({
    id: row.id,
    cve: row.cve,
    signature: row.signature,
    description: row.description,
    created_date: formatDateTime(row.created_date),
    updated_date: formatDateTime(row.updated_date),
  }));

  const [searchParamsRouter, setSearchParamsRouter] = useSearchParams();
  // Номер страницы — из URL (?page=N), по умолчанию 1
  const page = Math.max(1, Number(searchParamsRouter.get("page")) || 1);

  const setSearch = (item: SearchQueryParamsItems) => {
    const params = new URLSearchParams(searchParamsRouter);
    params.set("search", item.value);
    params.set("page", "1");
    setSearchParamsRouter(params);
  };

  // Зависим от факта входа, а не от объекта user: после refresh токена
  // объект меняется, и иначе список перезапрашивался бы лишний раз
  const isAuth = Boolean(user);

  useEffect(() => {
    if (!isAuth) return;
    dispatch(
      getCompromises({
        search: searchParamsRouter.get("search") ?? undefined,
        limit: PAGE_LIMIT,
        offset: (page - 1) * PAGE_LIMIT,
      }),
    );
  }, [dispatch, isAuth, searchParamsRouter, page]);

  const titles = [
    <>
      <GppMaybeOutlinedIcon sx={iconsStyle} />
      Уязвимости (CVE)
      <ArrowIcon className="arrowIcon" sx={arrowIconStyle} />
    </>,
    <>
      <DocIcon sx={iconsStyle} />
      Сигнатура
      <ArrowIcon className="arrowIcon" sx={arrowIconStyle} />
    </>,
    <>
      <CreateOutlinedIcon sx={iconsStyle} />
      Описание
      <ArrowIcon className="arrowIcon" sx={arrowIconStyle} />
    </>,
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
  ];

  return (
    <>
      <GeneralPageLayot
        title="Идентификаторы компромитации"
        subtitle="Список вредоносных паттернов и индикаторов"
        pagination={
          <PaginationCustom total={total} limit={limit} page={page} />
        }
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
      >
        <InputElement />

        {user ? (
          <TableGeneral onClick={openModal} titles={titles} rows={mappedRows} />
        ) : (
          <NotAuthTable />
        )}
      </GeneralPageLayot>
      {signature && (
        <ModalDescription
          item={signature}
          isOpen={isOpen}
          close={() => setIsOpen(false)}
        />
      )}
    </>
  );
};

export default CompromiseIdentity;
