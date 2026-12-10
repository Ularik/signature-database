import { Box, Typography } from "@mui/material";
import Paper from "@mui/material/Paper";
import GppMaybeOutlinedIcon from "@mui/icons-material/GppMaybeOutlined";
import DocIcon from "../Icons/DocIcon";
import CreateOutlinedIcon from "@mui/icons-material/CreateOutlined";
import AccessTimeIcon from "@mui/icons-material/AccessTime";
import UpdateIcon from "@mui/icons-material/Update";
import { Grid } from "@mui/material";
import LockIcon from "../Icons/LockIcon";
import MainButton from "../Buttons/MainButton";
import EnterWindow from "../../user/EnterWindow/EnterWindow";
import { useState } from "react";


const NotAuthTable = () => {
  const [open, setOpen] = useState(false);
  const handleOpen = () => setOpen(true);
  const handleClose = () => setOpen(false);
    
  const titleSignature = [
    <Typography>
      <GppMaybeOutlinedIcon sx={{ marginRight: "10px" }} />
      Уязвимости (CVE)
    </Typography>,
    <Typography>
      <DocIcon sx={{ marginRight: "10px" }} />
      Сигнатура
    </Typography>,
    <Typography>
      <CreateOutlinedIcon sx={{ marginRight: "8px" }} />
      Описание
    </Typography>,
    <Typography>
      <AccessTimeIcon sx={{ marginRight: "8px" }} />
      Создано
    </Typography>,
    <Typography>
      <UpdateIcon sx={{ marginRight: "8px" }} />
      Обновлено
    </Typography>,
  ];

  return (
    <Box
      component={Paper}
      sx={{
        backgroundColor: "inherit",
        display: "flex",
        flexDirection: "column",
        gap: "11px",
        color: "#FFFFFF",
      }}
    >
      <EnterWindow isOpen={open} close={handleClose} />
      <Box
        sx={{
          position: "absolute",
          inset: 0,
          backdropFilter: "blur(8px)",
          borderRadius: "20px",
          background:
            "linear-gradient(to bottom, rgba(30, 58, 95, 0) 0%, rgba(30, 58, 95, 0.9) 80% )",
          boxShadow:
            "0 10px 15px -3px rgba(0, 0, 0, 0.4), 0 25px 50px -12px rgba(0, 0, 0, 0.3)",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <LockIcon
          sx={{ height: "71px", width: "65px", marginBottom: "35px" }}
        />
        <Typography
          fontSize={"30px"}
          maxWidth={"793px"}
          textAlign={"center"}
          marginBottom={"88px"}
        >
          Доступно только для зарегистрированных пользователей
        </Typography>
        <Box>
          <MainButton
            text="Войти в систему"
            fonts={{ xs: "10px", sm: "20px" }}
            padding={{ xs: "11px 102px" }}
            borderRadius={{ xs: "10px", sm: "60px" }}
            onClick={handleOpen}
          />
        </Box>
      </Box>

      <Grid
        container
        spacing={3}
        id="title"
        paddingBlock={"15.84px"}
        sx={{
          paddingInline: "80px",
          background: "#283D5D",
        }}
      >
        {titleSignature.map((title, index) => (
          <Grid size="grow" key={index} justifyItems={"center"}>
            {title}
          </Grid>
        ))}
      </Grid>

      <Box height={"340px"}></Box>
    </Box>
  );
};

export default NotAuthTable;
